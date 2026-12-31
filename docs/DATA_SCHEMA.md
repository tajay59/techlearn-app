# TechLearn: Data Schema

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 3, 2026-12-16, brought up to date with `07cb12e`. Records the product owner's decisions of 2026-12-15 and 2026-12-16, and the defaults chosen while writing (section 16). No questions of its own remain open. Decision D-10 was refined the same day by the Security and Threat Model (SD-13: consent first) |
| **Describes** | `main` at `07cb12e` (2026-12-16: PR #16, which fixed most of the TAD's risks). First written from `791b6b7`. Written from the code; the production database was not inspected |
| **Related** | TAD section 8 · ADRs [0003](adr/0003-one-shared-mongodb-database.md), [0006](adr/0006-page-content-as-json-page-tree.md), [0008](adr/0008-versions-as-snapshots-publish-by-pointer.md), [0009](adr/0009-publish-the-reviewed-version.md), [0015](adr/0015-pluggable-file-storage.md), [0026](adr/0026-3d-viewer-and-map-blocks.md), [0027](adr/0027-separate-durable-and-cache-redis.md) · [PRD](PRD.md) · [TRD](TRD.md) · Security and Threat Model · [CLAUDE.md](../CLAUDE.md) · [EngSpec v2](../TechLearn_EngSpec_v2_final.md) §13, §15, §18 · Documentation index |

This document defines where TechLearn's data lives, the shape of every record, how records relate, who may read and change them, and how long they are kept. It is for backend developers, whoever looks after the database, and security reviewers.

It is the single source of truth for the data model. [ADR-0003](adr/0003-one-shared-mongodb-database.md) makes it the record of which service owns each collection and which other services read or write it. A pull request that changes a collection's shape, or adds an access by another service, updates this document in the same pull request.

It describes the data **as built**, from the code, and marks what is **planned**. Where the code differs from EngSpec §13, the code is described, and section 13.8 lists the differences. Problems found while writing it have IDs (`DATA-1` …) and are listed in section 15, with what `07cb12e` fixed. Problems already recorded in the TAD keep their `RISK-n` IDs.

---

## 1. Contents

2. [At a glance](#2-at-a-glance)
3. [Conventions](#3-conventions)
4. [Where data lives](#4-where-data-lives)
5. [Collections](#5-collections)
6. [The page tree](#6-the-page-tree)
7. [Redis keys](#7-redis-keys)
8. [Files](#8-files)
9. [Browser storage](#9-browser-storage)
10. [Relationships](#10-relationships)
11. [Access rules](#11-access-rules)
12. [Status models](#12-status-models)
13. [Data rules](#13-data-rules)
14. [Size and growth](#14-size-and-growth)
15. [Findings](#15-findings)
16. [Decisions and questions](#16-decisions-and-questions)
17. [Traceability](#17-traceability)

---

## 2. At a glance

- **One MongoDB database, `techlearn`**, on a single node, shared by all services ([ADR-0003](adr/0003-one-shared-mongodb-database.md)). Each service signs in as its own MongoDB user, with read and write access to that database only. 17 collections hold data today; two of them, `event_outbox` and `event_dead_letters`, only when events fail. `analytics_events` has indexes but nothing writes to it yet. #83 adds two, `series` and `series_versions` (section 5.20). Votes in polls are in `poll_votes`. Two more are planned: `series_follows` and `user_badges`.
- **Tutorial content is a JSON page tree**, stored whole in every saved version ([ADR-0006](adr/0006-page-content-as-json-page-tree.md), [ADR-0008](adr/0008-versions-as-snapshots-publish-by-pointer.md)). Readers get the version the tutorial points at (`published_version_id`).
- **Two Redis instances hold short-lived data** ([ADR-0027](adr/0027-separate-durable-and-cache-redis.md)). The durable one keeps what must not vanish before it expires: editing locks, sign-up and password-reset codes, socket tickets and the video job queue. The cache keeps what can be lost: caches, Kong's rate-limit counters, live MQTT values and pub/sub.
- **Uploaded files** live on two Docker volumes, or in an S3/R2 bucket. They are named by the asset's UUID, and uploads with the same content share one set of files.
- **The browser keeps** unsaved builder work (IndexedDB), reading progress and the shop cart (localStorage), the refresh token (an httponly cookie) and the access token (memory).
- **MongoDB and the files are backed up every night**, encrypted, and the newest 7 copies are kept, on the same server for now ([scripts/backup/](../scripts/backup/README.md)). Copies off the server (TRD AVL-2) are still to do.

The most serious open findings:
- **DATA-22:** events that fail are kept whole, one-time codes and invitation links included, and nothing expires them.

`07cb12e` fixed DATA-2 (one rate-limit counter for every visitor) and DATA-14, and part of six others (section 15). PR #22 fixed DATA-1: deleting one copy of a duplicated upload keeps the files the other copy uses. Of DATA-3, "where is this file used" finds the tutorials since 2026-12-22; that a use is recorded only when a file is picked, and never removed, waits for C-6.

What the decisions of 2026-12-15 and 2026-12-16 change (section 16):

| Area | Today | Decided |
|---|---|---|
| Versions | Versions that were labelled, reviewed, approved or published are kept for ever, plus the 50 newest others per tutorial | The same (built; versions from before then wait for the migration) |
| Deleting an account | Personal data is erased. A minimal record keeps bylines, and tutorials and uploads stay as they are | The same (built; the made-up address and user name go in the next release, C-4) |
| Deleting a tutorial | Archived tutorials only, and everything linked to the tutorial goes with it | The same (built) |
| Audit | `audit_log`: workflow transitions and admin actions, with who and when | The same (built) |
| Retention | Notifications 12 months, e-mail logs 90 days (no codes), sessions and failed events 30 days, analytics events and the audit log 2 years, the trash 7 days | The same |
| Schema checks | Each service's Pydantic models, and MongoDB `$jsonSchema` validators that warn (P2-14) | The validators reject what doesn't fit, one release later |
| Series | Built in #83, not deployed yet | `series` and `series_versions` in tutorial-svc, reviewed like tutorials |
| Polls | Votes are stored in `poll_votes`: one per learner per poll, and the first vote is final | The same |
| Parts lists | Products list tutorial slugs | A `parts_list` block in the page tree |
| Anonymous readers | Not counted | A random visitor ID in localStorage, stored only after the reader consents and never linked to an IP address; without consent, visits are counted instead (D-10, SD-13) |
| Shop prices | A floating-point number with no currency | Whole cents, in one store currency set in platform settings |
| Progress kept on the device | Copied to an account one tutorial at a time, when that tutorial is opened | Copied when an account is created, offered when signing in, then cleared from the device |

---

## 3. Conventions

### 3.1 Notation

Field tables have four columns:
- **Field.** Sub-document fields are dotted (`workflow.approved_by`); array items use `[]` (`quiz_results[].score`).
- **Type.** BSON types: `ObjectId`, `string`, `int`, `double`, `bool`, `date` (a UTC datetime), `object`, `array`. `uuid` means a UUID v4 stored as a string. Enumerations list their values.
- **Req.** ✓ always present (it may be `null` where the type allows); ○ optional, may be missing; **P** planned, not built.
- **Notes.** Rules, defaults, and who writes the field.

### 3.2 Identifiers and references

- `_id` is an `ObjectId` everywhere except six collections: `assets` (a `uuid`), `platform_settings` (the string `"platform"`), `simulation_sites` (the string `"allow_list"`), `storage_files` (the file's stored path), `handled_events` (the consumer group and the event's ID) and `scheduled_jobs` (the job's name).
- APIs return `_id` as a string named `id`.
- **Rule from now on** (default C-1, section 16.2): a reference has the same BSON type as the `_id` it points to. It is named `<thing>_id`, or `<verb>_by` when it points to a user (`uploaded_by`, `approved_by`). The services write them with `reference()` and look them up with `either_form()` (`techlearn_common.mongo`), which finds both forms.
  - **Converted:** `tutorials.author_id` and `workflow.*_by` in `tutorials` and `series`, and `simulation_sites.updated_by`, by `scripts/migrations/0006-author-references.py`.
  - **Still text:** `versions.created_by`, `assets.uploaded_by` and `deleted_by`, `notifications.user_id` and `tutorial_id`, `sessions.user_id`, `platform_settings.updated_by`. Release 0.14.0 reads these only as text, and a rollback to it must work. Every service now reads both forms, so the release after this one can write ObjectIds and convert the rest.

### 3.3 Times

Dates are BSON dates in UTC, in fields named `…_at`. Values outside MongoDB are the exceptions: the editing lock's `since` (an ISO 8601 string in Redis), WebSocket and Kafka payloads, and browser storage.

### 3.4 Names

- MongoDB fields are snake_case.
- Page-tree props mix camelCase and snake_case for historical reasons; the migrations have renamed props in both directions (section 6.6). New props use snake_case, as most recent blocks already do (default C-13).

### 3.5 Ownership and change rules

- **Each collection has one owner** ([ADR-0003](adr/0003-one-shared-mongodb-database.md)). Only the owner service changes a collection's shape. Section 5.2 lists every access by another service.
- **Changes are additive** (TRD AVL-4), so the previous release still runs after a deploy. Add fields and collections freely. To rename a field: add the new one, fill it from the old one, stop reading the old one, and remove it in a later release.
- **Schema checks** (decision D-8). Each owner service gives its collections a MongoDB `$jsonSchema` validator at start-up (`apply_schemas`). The schemas are in one place, `techlearn_common/schemas.py`, written from the field tables in this document:
  - `validationLevel: "moderate"`, so documents that already break the rules can still be updated.
  - `validationAction: "warn"` for one release (mismatches are only logged), then `"error"` (mismatched writes fail).
  - A schema says which fields a document must have and which type each known field has. Fields it doesn't know are allowed, because the previous release may still write one that this release dropped.
  - Validators don't check the page tree's `props` and `style`. `page_tree.py` and the frontend types check those.
  - A warning in MongoDB's log holds the whole document. While MongoDB only warns, there is therefore no validator on `users`, `sessions`, `mqtt_brokers`, `email_logs`, `event_outbox` and `event_dead_letters`. With `"error"`, MongoDB logs nothing, so they get theirs in the later release.
  - `scripts/data/check_documents.py` checks every collection, those six too. It only reads, and lists each document that doesn't fit by its `_id` and the names of its fields. Run it, and mend what it lists, before the release that rejects.
  - Setting a validator needs `collMod`, which `readWrite` doesn't include. `mongo/init/10-service-users.js` gives each service's user that right, on its own collections only. Without it the service works, and logs `schemas_not_allowed`.
- **The owner service creates its collection's indexes at startup.** `create_index` does nothing when the index already exists, so this is safe in every worker.
  - Each service lists its own in `db/indexes.py` (C-5); `techlearn_common.indexes` creates them. The collections of events belong to every service, and so do their indexes (`EVENT_INDEXES`).
  - Without a unique index the service doesn't start, because it is a rule for the data. Any other only saves time: a failure is logged.
  - Changing an existing index's options takes a new index under a new name at start-up, and a migration that removes the old one (section 13.7).

---

## 4. Where data lives

| Store | Holds | Location | Durability | Backed up |
|---|---|---|---|---|
| MongoDB 9.0, database `techlearn` | All records (section 5). Each service signs in as its own user (`auth_svc`, `user_svc`, …) with `readWrite` on `techlearn` and `collMod` on the collections it owns, created by `mongo/init/10-service-users.js` | Volume `mongodb_data` | Journaled; a single node, no replica | Nightly, encrypted; the newest 7 kept on the same server |
| Redis 7, durable (`redis`) | Locks, codes, socket tickets, asset-svc's counters, the video job queue (section 7) | Volume `redis_data` | An append-only file, written every second. Never evicts: when full (128 MB in development, 32 MB on the shared server), writes fail | No |
| Redis 7, cache (`redis-cache`) | Caches, Kong's rate-limit counters, live MQTT values, pub/sub channels (section 7) | Memory only | Lost on restart. Evicts the least recently used keys when full (128 MB in development, 64 MB on the shared server) | No, by design |
| Kafka | Events in flight, including one-time codes on `email.otp` and invitation links on `email.user_invited`; the services' Kafka users | The `kafka_data` volume; each service signs in as its own user ([ADR-0033](adr/0033-a-user-for-each-service-on-redis-and-kafka.md)) | `email.otp` 1 hour; `email.account_notice` and `email.user_invited` 1 day; other topics 7 days (the broker's default) | No, by design |
| File storage | Uploaded originals, optimised images, thumbnails, transcoded videos (section 8) | Volumes `techlearn_assets` and `techlearn_videos`, or an S3/R2 bucket (`STORAGE_BACKEND=s3`, [ADR-0015](adr/0015-pluggable-file-storage.md)) | Disk | The volumes: nightly, encrypted, with MongoDB |
| Mosquitto | Nothing yet: it refuses every client until device credentials are built ([ADR-0013](adr/0013-internal-mosquitto-broker-with-device-credentials.md)). Then the credentials and retained messages | Volume `mosquitto_data` | Disk | No |
| Browser | Unsaved builder work, reading progress, the shop cart, the refresh-token cookie, the access token (section 9) | Each person's browser | Until cleared | Not applicable |
| Container logs | The services' logs: user IDs, and IP addresses in auth-svc's security events. E-mail addresses are written as `[e-mail]` (`techlearn_common.logs`) | Docker's log files, 5 × 10 MB per container | Rotated | No |

---

## 5. Collections

### 5.1 Overview

| Collection | Owner | `_id` | Holds | Status | Section |
|---|---|---|---|---|---|
| `users` | user-svc | ObjectId | Accounts, roles, builder preferences | Live | 5.3 |
| `sessions` | auth-svc | string | One per sign-in: who, since when, hashes of the refresh token | Live | 5.24 |
| `tutorials` | tutorial-svc | ObjectId | Tutorial metadata, status, pointers to versions, search text | Live | 5.4 |
| `versions` | tutorial-svc | ObjectId | One page-tree snapshot per save | Live | 5.5 |
| `tracks` | tutorial-svc | ObjectId | The tracks shown on the home page | Live | 5.6 |
| `simulation_sites` | tutorial-svc | `"allow_list"` | The sites simulation blocks may show | Built (Security SD-7) | 5.23 |
| `progress` | tutorial-svc | ObjectId | One per learner and tutorial: reading, quizzes, flashcards, procedures | Live | 5.7 |
| `notifications` | tutorial-svc | ObjectId | In-app notifications, one per recipient | Live | 5.8 |
| `assets` | asset-svc | uuid | Uploaded files' metadata and processing state | Live | 5.9 |
| `asset_refs` | asset-svc | ObjectId | Which tutorial blocks use a file | Live; to be retired | 5.10 |
| `storage_files` | asset-svc | string | Counts of how many uploads share a file | Built but never filled; to be retired | 5.11 |
| `platform_settings` | settings-svc | `"platform"` | Site settings, theme, banners | Live | 5.12 |
| `font_pairings` | settings-svc | ObjectId | Font pairs and their scores | Live | 5.13 |
| `mqtt_brokers` | mqtt-svc | ObjectId | External brokers and their credentials | Live | 5.14 |
| `shop_products` | shop-svc | ObjectId | The hardware catalogue | Live | 5.15 |
| `email_logs` | notif-svc | ObjectId | One per attempt to send an e-mail | Live | 5.16 |
| `event_outbox` | Every service that publishes events | ObjectId | Events waiting for Kafka | Live; empty while Kafka is healthy | 5.22 |
| `event_dead_letters` | Every service that consumes events | ObjectId | Events whose handler kept failing | Live | 5.22 |
| `handled_events` | Every service that consumes events | String | The IDs of events already handled | Live | 5.22 |
| `analytics_events` | analytics-svc (planned) | ObjectId | Reading events | Indexes only | 5.17 |
| `audit_log` | tutorial-svc | ObjectId | Who did what, and when | Built (D-3) | 5.18 |
| `scheduled_jobs` | tutorial-svc | string | When a nightly job runs next | Built (D-1) | 5.25 |
| `poll_votes` | tutorial-svc | ObjectId | One vote per learner per poll | Built (D-7) | 5.19 |
| `series`, `series_versions` | tutorial-svc | ObjectId | Series pages and their snapshots | Built in #83, not deployed (D-6) | 5.20 |
| `series_follows`, `user_badges` | tutorial-svc | ObjectId | Followed series; badges for finished series | Planned | 5.21 |

### 5.2 Access by services that don't own the collection

As built:

| Service | Reads | Writes |
|---|---|---|
| auth-svc | `users`; `platform_settings.open_registration` | `users`: inserts at sign-up; `hashed_password` and `updated_at` on password reset; `last_login` at sign-in; on an accepted invitation, the password, `is_active`, `invite_status`, `activated_at`, `last_login` and `full_name`, removing the invitation fields |
| tutorial-svc | `users`: names for bylines and lock holders; the active editors and admins to notify. `sessions`: whether a WebSocket's session is still open | `asset_refs`: deletes a deleted tutorial's |
| search-svc | `versions` (the published version); `tutorials` (search) | `tutorials.search_text` |
| notif-svc | `users`: whether an account still exists; `platform_settings.theme.brand_primary`: the colour of the buttons | None |
| asset-svc | `tutorials`: titles for "where used" | None |
| mqtt-svc | `tutorials` (status and version pointers), `versions` (each tutorial's latest, published, review and approved versions): the MQTT topics in use (SD-2) | None |
| user-svc | None | `sessions`: ends a person's sessions on a role change and a deactivation, and deletes them with the account. |
| auth-svc, user-svc, settings-svc, mqtt-svc, asset-svc, shop-svc | None | `audit_log`: inserts only, for the admin actions they carry out (C-7) |
| Every service | `event_outbox`: each producer sends any queued event, whichever service queued it | `event_outbox` (producers, and asset-svc's Celery worker; notif-svc removes e-mails to a deleted account's address); `event_dead_letters` (consumers) |
| `scripts/seed-admin.py` | `users` | `users`: inserts the first admin |

Added by this document:

| Service | Reads | Writes |
|---|---|---|
| asset-svc | `versions.asset_ids`, `shop_products.image_ids`, `platform_settings.banners`: whether a file is in use (C-6) | None |
| shop-svc | `tutorials.published_parts`, `slug`, `title`, `status`: which tutorials use a product (D-9) | None |
| search-svc | `series.listing` for series in results (PRD SER-4) | `tutorials.search_text` (unchanged) |

### 5.3 `users`

Accounts. The owner is user-svc; auth-svc also writes sign-ups, password resets and sign-in times.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `username` | string | ✓ | Unique. At sign-up: 2–50 characters, letters, digits, `_` and `-`. No rule for accounts an admin creates. Invitations use the part of the e-mail address before `@`, with a random suffix (`-1a2b`) if that is taken |
| `email` | string | ✓ | Unique. Validated as an address; stored in small letters (C-3). Older ones have capitals until `scripts/migrations/0007-email-addresses.py` has run. Every lookup ignores case (`techlearn_common.emails`) |
| `hashed_password` | string | ✓ | Argon2id (`$argon2id$v=19$m=65536,t=3,p=4$…`, TRD SEC-2). Older accounts have bcrypt, cost 12 (`$2b$12$…`), until their owner next signs in, when it is replaced; both formats are read. An empty string until an invited person accepts the invitation; sign-in treats an empty hash as a wrong password |
| `full_name` | string | ✓ | The display name, used for bylines and lock holders. Sign-up copies the username into it |
| `role` | enum | ✓ | `admin`, `author`, `editor` or `viewer`, which sign-up gives. Accounts from before PRD ACC-9 may still hold `student`: every service takes it for `viewer`, and `scripts/migrations/0010-reader-role.py` changes it. The next release drops it |
| `is_active` | bool | ✓ | When `false`, the person can't sign in, refresh a session or reset a password. Invited accounts start `false` and become `true` when the invitation is accepted |
| `invite_status` | enum | ○ | On invited accounts: `pending`, then `active` once accepted. The API reports `active` when the field is missing. `disabled` is in the model but never written |
| `invite_token_hash` | string | ○ | SHA-256 (hex) of the random token in the invitation link; the token itself is never stored. Inviting the same address again replaces it, which voids the old link. Removed on acceptance; never returned by the API |
| `invite_expires_at` | date | ○ | 7 days after the invitation (`INVITE_VALID_DAYS`). Removed on acceptance |
| `activated_at` | date | ○ | When the invitation was accepted |
| `created_at` | date | ✓ | |
| `last_login` | date or null | ✓ | Set after each successful sign-in |
| `age_confirmed_at` | date | | When the person confirmed at sign-up that they are 16 or older (Security SD-12). No date of birth is stored. Missing for accounts made before this field and for invited accounts |
| `updated_at` | date | ○ | Written only by password reset and the seed script |
| `editor_prefs` | object | ○ | The builder's panel state, written by the user: `collapsed_sections` (`"<block type>.<section>": bool`), `pinned_fields` (`"<block type>": [field paths]`), `extra` (free-form) |
| `mfa` | object | ○ | Two-step sign-in ([ADR-0031](adr/0031-second-factor-for-admins-and-editors.md), TRD SEC-9). Admins and editors must have it, others may. Written and read only by auth-svc; user-svc returns only `second_factor`, whether it exists. Removed when it is turned off or reset |
| `mfa.totp_secret_enc` | string | ✓ in `mfa` | The authenticator app's secret (20 random bytes), encrypted with Fernet under its own key, `MFA_ENCRYPTION_KEY`, which only auth-svc holds (C-8) |
| `mfa.enrolled_at` | date | ✓ in `mfa` | When the present app was set up |
| `mfa.last_step` | int | ✓ in `mfa` | The last 30-second step accepted. Only a later step is accepted, so a code can't be used twice |
| `mfa.recovery_codes[]` | object | ✓ in `mfa` | 10 codes, each with `hash` (Argon2id; one salt for the set) and `used_at` (date or null). New codes replace the whole list |
| `deleted_at` | date | ○ | When the account was deleted. Only the minimal record that keeps the byline is left then (D-2, section 13.3). An account with it is no account: every lookup leaves it out |
| `deletion` | object | ○ | Only while a deletion is under way: `by` and `by_role` (the admin) and `audit_id` (its `audit_log` entry). It lets an interrupted deletion be finished, once |

```js
{
  _id: ObjectId("6760a1f2c3d4e5f601234567"),
  username: "ada_l",
  email: "ada@example.org",
  hashed_password: "$2b$12$…",
  full_name: "Ada Lovelace",
  role: "author",
  is_active: true,
  created_at: ISODate("2026-12-15T10:02:11Z"),
  last_login: ISODate("2026-12-15T14:40:03Z"),
  editor_prefs: {
    collapsed_sections: { "hero.typography": true },
    pinned_fields: { hero: ["typography.color"] },
    extra: {}
  }
}
```

| Index | Options | Created by | Used for |
|---|---|---|---|
| `email_unique`: `{email: 1}` | unique, partial: `{email: {$gt: ""}}`, which is every string | user-svc | One account per address. A deleted account's record needs none (C-4). MongoDB doesn't use an index with a `$type` condition to find an address |
| `username_unique`: `{username: 1}` | unique, partial, in the same way | user-svc | Checks at sign-up |
| `email_any_case`: `{email: 1}` | collation `en`, strength 2 | user-svc | Finding an address whatever its capitals (C-3) |
| `{role: 1}` | | user-svc | Finding every editor and admin to notify |
| `{invite_token_hash: 1}` | sparse | user-svc | Finding an invitation from its link |

Notes:
- Size: about 1 KB a document. Year one: about 500 learners (PRD M-5) and a few staff.
- A pending sign-up waits in Redis until its code is confirmed (section 7). Only then is the document inserted.
- Users can't change their own name or e-mail address. `PUT /users/{id}` is for admins only, and the only write a user can make to their own record is `editor_prefs`. PRD ACC-6 ("edit my profile") is marked Live, so the profile page should be checked against it.

### 5.4 `tutorials`

One document per tutorial. The page content is in `versions`; this document holds the metadata, the status and pointers to versions.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `slug` | string | ✓ | Unique. Made from the title at creation (`python-slugify`), with `-1`, `-2` … added on a clash. No route changes it, so links by slug (the shop, banners) stay valid. Since PR #60 it can change until the first publication and is fixed from then on, even after an unpublish |
| `title` | string | ✓ | |
| `subtitle` | string | ✓ | Default `""` |
| `description` | string | ✓ | Default `""` |
| `category` | string | ✓ | A copy of the track's **name**, which lists, the Learn page and search show and filter on. Renaming the track rewrites it. Older tutorials may have free text, or `""`. The link itself is `track_id` (C-2) |
| `tags` | array of string | ✓ | |
| `author_id` | ObjectId | ✓ | → `users`. Text on older tutorials, until migration 0006 has run |
| `status` | enum | ✓ | `draft`, `in_review`, `approved`, `published`, `archived` (section 12.1) |
| `published_version_id` | ObjectId or null | ✓ | → `versions`: what readers and search see. Publish sets it to the approved version, and push-live to the version the editor names ([ADR-0009](adr/0009-publish-the-reviewed-version.md)). Unpublish and archive don't clear it |
| `published_at` | date or null | ○ | Missing on some samples that were never published. Set by publish. Push-live doesn't change it, and unpublish doesn't clear it |
| `search_text` | string | ✓ | Text that search-svc extracts from the published version, without hidden blocks (section 6.3); `""` while there is none. Left out of the public by-slug response |
| `created_at`, `updated_at` | date | ✓ | `updated_at` changes on metadata edits, saves and status changes, but not on restore |
| `metadata.difficulty` | string | ○ | `beginner`, `intermediate` or `advanced` by convention; not checked |
| `metadata.read_time_minutes` | int | ○ | |
| `metadata.seo_title`, `metadata.seo_description` | string | ○ | EngSpec's `og_image_asset_id` isn't built |
| `theme.heading_font`, `theme.body_font` | string or null | ○ | Fonts for this tutorial only (PRD BLD-5) |
| `workflow.submitted_at`, `workflow.submitted_by` | date; string | ○ | The latest submission |
| `workflow.review_version_id`, `workflow.review_version_number` | ObjectId; int | ○ | The version under review: the latest save at submission ([ADR-0009](adr/0009-publish-the-reviewed-version.md)). Removed by request changes and unpublish |
| `workflow.changes_requested_at`, `workflow.changes_requested_by` | date; string | ○ | The latest request for changes |
| `workflow.withdrawn_at` | date | ○ | When its author last took it back from review |
| `workflow.approved_at`, `workflow.approved_by` | date; string | ○ | The latest approval |
| `workflow.approved_own` | bool | ○ | Whether the approver wrote or submitted it: only for an admin while no other is active. Removed by submit |
| `workflow.approved_version_id`, `workflow.approved_version_number` | ObjectId; int | ○ | Copied from the review pin at approval. Removed by submit, request changes and unpublish |
| `workflow.published_by` | string | ○ | Who last published |
| `workflow.pushed_live_at`, `workflow.pushed_live_by` | date; string | ○ | The latest push live |
| `workflow.archived_at`, `workflow.archived_by` | date; string | ○ | |
| `workflow.unarchived_at`, `workflow.unarchived_by` | date; string | ○ | Who last brought it back from the archive |
| `interactivity_rules` | array | ✓ | Always `[]`; reserved for PRD BLD-12 |
| `track_id` | ObjectId or null | | → `tracks` (C-2, since 0.4.0). Set with `category` when a track is chosen; cleared when the track is deleted. Older tutorials get it from `scripts/migrations/0001-tutorial-track-id.py`; until then they count for the track that has their category's name |
| `series_id` | ObjectId or null | ○ | → `series`. A tutorial is in at most one series (PRD SER-7, C-10). Set and cleared by series saves and workflow steps (section 5.20); missing on tutorials never in a series. #83 |
| `published_parts[]` | object | P | `product_id` (ObjectId) and `quantity` (int): the `parts_list` items of the published version, summed per product. tutorial-svc writes it whenever `published_version_id` changes (D-9, C-11) |

```js
{
  _id: ObjectId("6760b0a1c3d4e5f601234570"),
  slug: "wiring-the-bme280",
  title: "Wiring the BME280",
  subtitle: "Temperature, humidity and pressure over I²C",
  description: "Connect a BME280 to an ESP32 and stream readings over MQTT.",
  category: "IoT",
  tags: ["i2c", "esp32", "mqtt"],
  author_id: "6760a1f2c3d4e5f601234567",
  status: "published",
  published_version_id: ObjectId("6760b7c4c3d4e5f601234599"),
  published_at: ISODate("2026-12-15T16:00:00Z"),
  search_text: "Wiring the BME280 Connect the sensor …",
  created_at: ISODate("2026-12-15T11:00:00Z"),
  updated_at: ISODate("2026-12-15T16:00:00Z"),
  metadata: { difficulty: "beginner", read_time_minutes: 20 },
  workflow: {
    submitted_at: ISODate("2026-12-15T14:00:00Z"), submitted_by: "6760a1f2c3d4e5f601234567",
    review_version_id: ObjectId("6760b7c4c3d4e5f601234599"), review_version_number: 7,
    approved_at: ISODate("2026-12-15T15:10:00Z"), approved_by: "6760a1f2c3d4e5f601234568",
    approved_version_id: ObjectId("6760b7c4c3d4e5f601234599"), approved_version_number: 7,
    published_by: "6760a1f2c3d4e5f601234569"
  },
  interactivity_rules: []
}
```

| Index | Options | Created by | Used for |
|---|---|---|---|
| `{slug: 1}` | unique | tutorial-svc | Reader URLs, links |
| `{author_id: 1}` | | tutorial-svc | An author's tutorials |
| `{tags: 1}` | | tutorial-svc | Tag filters |
| `{track_id: 1}` | | tutorial-svc | A renamed or deleted track's tutorials (C-2) |
| `{status: 1, category: 1}`, `{status: 1, track_id: 1, category: 1}`, `{status: 1, author_id: 1}` | | tutorial-svc | The home page's counts by track and of authors (PR #60) |
| `full_text_search` | text: `title` (weight 10), `tags` (5), `subtitle` (3), `description` (2), `search_text` (1) | tutorial-svc | search-svc |
| `{status: 1, published_at: -1}` | | tutorial-svc | The published list, the newest first |
| `{series_id: 1}` (#83) | | tutorial-svc | A series' tutorials |
| Planned: `{"published_parts.product_id": 1}` | | tutorial-svc | The shop's "used in" |

Each `workflow` field keeps only the latest event of its kind; `audit_log` keeps the history (section 5.18).

Size: 2–5 KB, plus `search_text` (up to tens of KB for a long tutorial). Year one: 50 published (PRD M-1) plus drafts. At scale: 10,000 (TRD CAP-2).

### 5.5 `versions`

One page-tree snapshot per save ([ADR-0008](adr/0008-versions-as-snapshots-publish-by-pointer.md)).

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `tutorial_id` | ObjectId | ✓ | → `tutorials` |
| `version_number` | int | ✓ | 1, 2, 3 … per tutorial: the highest so far plus one, read and then inserted. Nothing makes it unique (DATA-21) |
| `created_at` | date | ✓ | |
| `created_by` | string | ✓ | `users._id` as a string (DATA-4) |
| `label` | string or null | ✓ | The name given when saving (`_label`, at most 200 characters). A restore writes `Restored from v{n}` |
| `type` | enum | ✓ | `manual` for every save from the builder. `autosave` only when a client leaves out `_save_type`, which the builder never does. A save with any other `_save_type` is refused (422), so a client can't write EngSpec's `published`, which the builder's version panel has a style for |
| `page_tree` | object | ✓ | Section 6 |
| `pinned_by` | array of enum | ○ | `label`, `review`, `approved`, `published`: the reasons the version is kept for ever. A reason is added when it first applies and never removed, so earlier reviewed and published versions stay too (D-1, section 13.2). Missing on older versions, like `pins_tracked`. Neither is in the API |
| `pins_tracked` | bool | ○ | `true` when `pinned_by` tells all: the version was saved since the pins exist, or the migration has worked them out. Only such a version can be deleted |
| `asset_ids` | array of uuid | P | Every asset the page tree refers to, by ID or by `/media/` URL. tutorial-svc works it out on save (C-6) |

| Index | Options | Created by | Used for |
|---|---|---|---|
| `{tutorial_id: 1, version_number: -1}` | Planned: unique (DATA-21) | tutorial-svc | The latest version; history; counting for the nightly run |
| Planned: `{asset_ids: 1}` | | tutorial-svc | Whether a file is in use |

- **Retention:** pinned versions for ever, and the 50 newest others (section 13.2).
- **Size:** a page tree is 20–100 KB (EngSpec §15.3 assumes 100 KB).
- **Readers:** tutorial-svc (the builder, history, compare, publishing, the reader route) and search-svc (the published version).

### 5.6 `tracks`

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `name` | string | ✓ | Shown on the home page. Its tutorials keep a copy in `tutorials.category`, which a rename rewrites (C-2) |
| `slug` | string | ✓ | Unique |
| `color` | string | ✓ | Hex colour; default `#1f8a5b` |
| `description` | string | ✓ | |
| `order` | int | ✓ | Sort order |
| `created_at`, `updated_at` | date | ✓ | |

- Index: `{slug: 1}`, unique, created by tutorial-svc.
- Six tracks (Electronics Basics, IoT, MQTT, Computer Algorithms, Vue, Security; `utils/default_tracks.py`) are added when the collection is empty, so one that an admin deletes stays away. Their names match the published tutorials' categories. Until 0.4.0 the defaults were Vue, IoT, Security, Pedagogy, Writing and Platform; `scripts/data/home_tracks_2026_12.py` updates a site seeded with those, once.
- The home page shows only tracks with at least one published tutorial.
- The API adds `tutorial_count`: published tutorials with the track's `track_id`, plus those without one whose `category` matches the track's name, ignoring case. One pass for all tracks (C-2).

### 5.7 `progress`

One document per signed-in learner and tutorial.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `user_id` | ObjectId | ✓ | → `users` |
| `tutorial_id` | ObjectId | ✓ | → `tutorials` |
| `read_percentage` | double | ✓ | 0–100, sent by the browser |
| `last_block_id` | string | ○ | The block at the last reading position |
| `time_spent_seconds` | int | ○ | A running total, sent by the browser |
| `started_at` | date | ✓ | |
| `last_accessed` | date | ✓ | |
| `completed` | bool | ✓ | True if the last write reported 100 %; a later, lower value sets it back to false |
| `completed_at` | date or null | ○ | Set each time 100 % is reported; never cleared |
| `quiz_results[]` | object | ○ | One per quiz block: `quiz_block_id`, `score`, `max_score`, `passed`, `attempts`, `last_attempt`. The browser reports the score and whether it passed (DATA-17); a score above `max_score` is refused |
| `flashcard_results[]` | object | ○ | One per flashcard block: `block_id`, `known` and `learning` (lists of card IDs), `updated_at` |
| `procedure_results[]` | object | ○ | One per procedure block: `block_id`, `checked` (step IDs), `updated_at` |

- **Indexes:** `{user_id: 1, tutorial_id: 1}` unique, `{tutorial_id: 1}`, and `{last_accessed: 1, user_id: 1, time_spent_seconds: 1}` for the home page's figures (PR #60), all created by tutorial-svc.
- **Writers:** only tutorial-svc, on behalf of the signed-in learner, and only for a published tutorial (`404` otherwise). Every write is an upsert, so the document appears with the first progress, quiz, flashcard or procedure write. A block's entry is made in one step, so two quick saves make one. Starting a flashcard deck over saves the emptied lists.
- **Readers:**
  - the learner (resume, profile);
  - admin analytics (`/tutorials/admin/analytics`);
  - the public home-page figures (`/tutorials/public/stats`: learners active in the last 7 days, reading hours in the last 30).
- **Progress kept on the device** (D-12). Today a signed-in reader's device progress is merged one tutorial at a time, when they open that tutorial. Decided:
  - When a reader creates an account, everything in `techlearn_progress` (section 9) is copied into `progress`.
  - When they sign in to an existing account, they are asked first ("Add the reading progress on this device to your account?"), because on a shared computer it may be someone else's.
  - When copying, the higher `read_percentage` and the longer `time_spent_seconds` win. The device copy is then cleared.
- **Series:** series progress (PRD SER-11) and badges (SER-12) are worked out from `completed`; they need no new field.
- **Size:** about 1 KB. Year one: about 2,500 documents (500 learners × 5 tutorials).

### 5.8 `notifications`

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `user_id` | string | ✓ | The recipient; text until a later release (3.2) |
| `event` | enum | ✓ | `submitted`, `approved`, `published`, `unpublished`, `transcode_ready`, `transcode_failed` |
| `message` | string | ✓ | The text, with the tutorial's title at the time |
| `tutorial_id` | string or null | ✓ | → `tutorials`; text until a later release (3.2) |
| `read` | bool | ✓ | |
| `created_at` | date | ✓ | |

- **Written by** tutorial-svc's Kafka consumer, one document per recipient:

  | Event | Recipients |
  |---|---|
  | `submitted` | Every active editor and admin |
  | `approved` | Every active admin |
  | `published`, `unpublished` | The author |
  | `transcode_ready`, `transcode_failed` | The uploader |

- The same message is also sent live through Redis pub/sub, on `notifications:{user_id}` or once on `notifications:role:{role}`, with a `type` (`workflow` or `asset`) that isn't stored.
- Kafka delivers events at least once. A repeat is dropped by its `event_id` (5.22), so a notification is stored twice only if the service stops at the wrong moment.
- **Planned events:** `changes_requested` (PRD NTF-4), `lock_released` (NTF-5), `series_tutorial_published` (SER-13).
- **Indexes:** `{user_id: 1, created_at: -1}`, and a TTL index on `created_at` of 365 days (D-4).
- A person's notifications go with their account (section 13.3), and an event about someone whose account is gone stores nothing for them.
- `GET /api/v1/notifications/admin/audit` lists everyone's, for admins. It is deprecated: the audit page reads `audit_log` (5.18).

### 5.9 `assets`

Uploaded files: their metadata and processing state. The files themselves are described in section 8.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | uuid | ✓ | Also the file names' stem and the public URL |
| `filename` | string | ✓ | `{id}` plus the original name's extension |
| `original_name` | string | ✓ | The uploaded file's name, cleaned; editable (up to 255 characters) |
| `mime_type` | string | ✓ | Detected from the content (libmagic), not the name |
| `asset_type` | enum | ✓ | `image`, `video`, `pdf`. Planned: `model` for GLB files ([ADR-0026](adr/0026-3d-viewer-and-map-blocks.md)) |
| `size_bytes` | int | ✓ | The upload's size; counted against the quota |
| `optimized_size_bytes` | int or null | ✓ | Images: the size of the WebP copy |
| `storage_path` | string | ✓ | The original file. With the local backend, a stored reference is an absolute path inside the container; with S3/R2 it is the object key (section 8) |
| `optimized_path` | string or null | ✓ | Images: WebP, at most 1920 × 1920 |
| `sized_paths` | object | | Images: narrower WebP copies by variant (`w640`, `w960`, `w1920`), each added when first requested |
| `thumbnail_path` | string or null | ✓ | Images: 200 px WebP. PDFs: the first page, 400 px wide, WebP. Videos: a JPEG frame from 10 % into the video, set when transcoding ends |
| `transcoded_path` | string or null | ✓ | Videos: MP4 (H.264, 8 bits, 4:2:0), at most 1920 × 1080 or 1080 × 1920, metadata removed |
| `transcode_status` | enum | ✓ | `pending`, `processing`, `ready`, `failed`; `n_a` for images and PDFs (section 12.2) |
| `transcode_progress` | int or null | ✓ | 0–100 while processing |
| `transcode_codec` | string or null | ✓ | `h264` once processing starts |
| `transcode_job` | string | | The job that converts the video. Only it may change the status; removed when it ends |
| `transcode_beat_at` | date | | Set at least once a minute while it is converted; removed when it ends. After 30 minutes of silence the video is queued again |
| `error_message` | string or null | ✓ | On failure, a sentence for the uploader. FFmpeg's own words are in the worker's log |
| `uploaded_by` | string | ✓ | → `users`; text until a later release (3.2) |
| `uploaded_at` | date | ✓ | |
| `deleted_at`, `deleted_by` | date and string, or null | ✓ | Set when the asset is moved to the trash (section 8.4) |
| `tags` | array of string | ✓ | Lower case, 1–64 characters each |
| `alt_text` | string | ✓ | Up to 500 characters |
| `content_hash` | string | ✓ | SHA-256 of the upload, in hex; used for de-duplication |
| `image_width`, `image_height` | int or null | ✓ | The optimised image's size |
| `focal_x`, `focal_y` | double | ○ | 0–1: the point to keep when an image is cropped |
| `purpose` | enum | ○ | `general`, `product`, `tutorial` |

- **Indexes:**
  - text on `original_name` (the library's search no longer uses it: it found whole words only);
  - `{content_hash: 1, deleted_at: 1}`;
  - `{deleted_at: 1, uploaded_at: -1}`: the library as it opens;
  - `{deleted_at: 1, asset_type: 1, uploaded_at: -1}`;
  - `{deleted_at: 1, purpose: 1, uploaded_at: -1}`;
  - `{deleted_at: 1, tags: 1, uploaded_at: -1}`;
  - `{uploaded_by: 1, deleted_at: 1, uploaded_at: -1}`;
  - `{deleted_at: -1}`.
- **The public address** isn't stored: `/media/{id}`, or `{CDN_BASE_URL}/{id}` with a CDN, is worked out for each answer.
- **Who uploads:** authors, editors and admins.
- **Quotas:** the sum of `size_bytes` over assets that aren't in the trash, cached for 60 seconds. All uploads together are held to `STORAGE_QUOTA_GB` (100 GB by default), and each uploader other than an admin to `STORAGE_QUOTA_PER_USER_GB` (20 GB). A de-duplicated copy counts again, although it takes no extra space (DATA-21).
- **Size:** about 1 KB a document. Year one: hundreds to a few thousand.

### 5.10 `asset_refs` (to be retired)

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `asset_id` | uuid | ✓ | → `assets` |
| `tutorial_id` | string | ✓ | The tutorial's ID as text; asset-svc turns it into an ObjectId to look the tutorial up (DATA-3) |
| `block_id` | string | ✓ | |
| `field` | string | ✓ | Always `""` from the builder |

- **Index:** `{asset_id: 1, tutorial_id: 1, block_id: 1}`, unique.
- **Written** when an author picks a file in the asset picker (`POST /assets/{id}/ref`: the tutorial's author, or an editor or admin; the file and the tutorial must exist). Removed when the asset is purged, and with a deleted tutorial.
- **Retired** once `versions.asset_ids` exists (C-6).

### 5.11 `storage_files` (to be retired)

- **Fields:** `_id` (string: the file's stored reference) and `ref_count` (int).
- **Meant to** count how many asset documents share a file, so that the file is deleted only with the last of them.
- **In practice never filled.** The counting functions are synchronous, and asset-svc calls them with its asynchronous database client, so the count is never written and the collection is empty (DATA-1).
- **Retired with the fix:** the holders of a file are counted by querying `assets` instead (C-6).

### 5.12 `platform_settings`

A single document, `_id: "platform"`. Every read and write uses the filter `{}`.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `theme.brand_primary` | string | ✓ | The light brand colour, `#rrggbb`, default `#133250`. White text on it and the colour on the page reach 4.5:1 (Design Brief 3.3); a colour stored before 0.15 may not |
| `theme.brand_primary_dark` | string | | The brand colour of dark mode, only if an admin chose one. Missing: the web app derives it. Saving a light colour without a dark one removes it |
| `theme.font_family` | string | ✓ | One of five CSS font-family values, default `Geist, system-ui, sans-serif`. Older documents have `Inter`, which nobody chose; it is read as the default |
| `theme.border_radius` | string | ✓ | `0px`, `3px`, `6px` (default), `10px`, `16px` or `24px`. Older documents have `8px`, read as `6px` |
| `theme.brand_secondary`, `.brand_accent`, `.background`, `.surface`, `.text_primary`, `.text_secondary`, `.hero_bg`, `.code_theme` | string | ✓ | No longer used. Kept because releases up to 0.14 read them |
| `video_max_upload_mb` | int | ✓ | 1 to 590. The largest video asset-svc accepts (PRD MED-3). Without a settings document it uses its own `VIDEO_MAX_UPLOAD_MB` |
| `open_registration` | bool | ✓ | Read by auth-svc at sign-up |
| `site_name` | string | ✓ | 1–200 characters |
| `site_description` | string | ✓ | Up to 500 characters |
| `banners[]` | object | ✓ | Exactly 5 home-page slides: `id`, `kind` (`tutorial` or `product`), `eyebrow`, `tag`, `title`, `desc`, `cta`, `href`, `meta`, `accentDot`, `media_url`, `media_type`, `media_position` (`top`, `center` or `bottom`: which part of the picture stays in view when it is cropped; optional, centre when missing). `href` and `media_url` must start with `http://`, `https://` or `/`. Since 0.4.0 the home page shows only `kind`, `tag`, `title`, `desc`, `href`, `media_url`, `media_type` and `media_position`; `eyebrow`, `cta`, `meta` and `accentDot` are kept but not shown |
| `updated_at` | date | ✓ | |
| `updated_by` | string or null | ✓ | → `users`; text until a later release (3.2) |
| `map_tiles.url`, `map_tiles.attribution` | string | P | The tile source for the map block ([ADR-0026](adr/0026-3d-viewer-and-map-blocks.md), TAD TQ-1) |
| `store_currency` | string | P | The shop's one currency, as an ISO 4217 code (for example `USD`). Every price is in it (D-11) |

- **Seeding:** at startup, with a fixed `_id`, so workers starting together create only one document.
  - The seeded banners are placeholders that link to tutorials and products that don't exist.
  - The home page checks each slide when it shows it: a slide whose tutorial isn't published, or whose product isn't in the shop, is left out, and with no slide left the band is hidden. The slide's facts (track, minutes and difficulty, or part number, price and stock) and its button words come from that tutorial or product, not from the stored slide.
  - At each start, banner `media_url`s in the old `/assets/…` form are rewritten to `/media/{id}`, unless an admin saves banners at that moment: theirs stay, and the next start looks at them.
- **Caches:** the theme and banners are cached in Redis (`cache:theme` for 1 hour, `cache:banners` for 5 minutes).

### 5.13 `font_pairings`

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `font_a`, `font_b` | string | ✓ | Stored in alphabetical order; must be different |
| `score` | int | ✓ | 0–100 |

- **Index:** `{font_a: 1, font_b: 1}`, unique.
- **Seeding:** 16 pairs, only of fonts authors can choose, are seeded when the collection is empty. Seeding is safe when two workers start at once. So a pair an admin deletes stays deleted, but deleting all of them brings the defaults back at the next start.
- **Access:** anyone can read; admins write.

### 5.14 `mqtt_brokers`

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `name` | string | ✓ | |
| `type` | enum | ✓ | `external` (the default) or `internal`. An `internal` broker can't be deleted, but the code never creates one, and the subscriber connects only to active `external` brokers |
| `url` | string | ✓ | `mqtt://host:port`, or `mqtts://host:port` for TLS; checked when saved |
| `username` | string or null | ✓ | |
| `password_encrypted` | string or null | ✓ | Encrypted with Fernet under `FERNET_KEY`; never returned by the API (TRD SEC-5). Changing the key makes every stored password unreadable |
| `qos_default` | int | ✓ | 0–2 by convention; not checked |
| `reconnect_delay_ms` | int | ✓ | |
| `active` | bool | ✓ | The subscriber connects to active brokers that have a topic in use; it checks the list every 10 seconds. It runs in one worker at a time, chosen through the Redis key `mqtt:subscriber:leader` |
| `created_by` | ObjectId | ✓ | |
| `created_at` | date | ✓ | There is no `updated_at` |

- **Index:** `{active: 1}`.
- **Device credentials** for the internal broker ([ADR-0013](adr/0013-internal-mosquitto-broker-with-device-credentials.md)) will live in Mosquitto, not in this collection.

### 5.15 `shop_products`

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `sku` | string | ✓ | Unique among products that aren't deleted; 3–64 characters: letters, digits, `-`, `_` |
| `category` | enum | ✓ | `mcu`, `sensors`, `pcbs`, `cables`, `tools` |
| `name` | string | ✓ | 1–200 characters |
| `description` | string | ✓ | Up to 2,000 characters |
| `tags` | array of string | ✓ | Up to 20 |
| `price` | double | ✓ | 0–100,000, with no currency. Replaced by `price_minor` (D-11) |
| `price_minor` | int | P | The price in whole minor units (cents): 12.99 is stored as `1299`. Its currency is `platform_settings.store_currency`, and orders will copy both (D-11) |
| `stock` | enum | ✓ | `in_stock`, `low`, `backorder` |
| `stock_count` | int or null | ✓ | 0–100,000 |
| `badge` | enum or null | ✓ | `staff_pick`, `best_seller`, `new`, `bundle_savings`, `workshop_favourite` |
| `bundle_savings` | int or null | ✓ | The amount saved, in the price's units. Planned: in minor units, like `price_minor` |
| `tutorial_paths` | array of string | ✓ | Slugs of the tutorials that use the product, up to 20, typed in by an admin. Replaced by `tutorials.published_parts` (D-9) |
| `image_ids` | array of uuid | ○ | Up to 20; → `assets`. Missing on the seeded samples |
| `is_active` | bool | ✓ | Deleting a product sets this to false; inactive products are hidden |
| `created_at`, `updated_at` | date | ✓ | |

- **Indexes created by shop-svc:**
  - `{sku: 1}` unique among products with `is_active: true` (`sku_active`); `{badge: 1}`; `{is_active: 1}`;
  - `{category: 1, stock: 1, sku: 1}`, `{category: 1, stock: 1, price: 1}`, `{category: 1, stock: 1, name: 1}`;
  - text index `products_text_search`: `name` (weight 10), `sku` (8), `tags` (4), `description` (1).
- **Seeding:** 20 products when the collection is empty (safe when two workers start at once). A deleted product stays in the collection, so the samples never come back, even when all are deleted.
- **The planned store** (PRD SHOP-6) will add carts and orders. They will be designed once PRD Q-3 (the payment provider and taxes) is answered. How prices are stored is already decided (D-11): money is always a whole number of minor units, never a floating-point number.

### 5.16 `email_logs`

One document per attempt to send an e-mail: the type, the recipient and the outcome, never the event itself (since `07cb12e`).

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `topic` | string | ✓ | `email.otp`, `email.account_notice`, `email.user_invited` |
| `to` | string | ✓ | The recipient |
| `status` | enum | ✓ | `pending`, `sent`, `error` |
| `type` | string | ○ | Written with the record: `otp_registration`, `otp_password_reset`, `user_invited`, or an account notice's `kind`. Older records have it only if the e-mail was sent; `user_created` in records from before the welcome e-mail was removed |
| `sent_at` | date or null | ✓ | |
| `error` | string or null | ✓ | |
| `created_at` | date | ✓ | |
| `payload` | object | ○ | Only in documents written before `07cb12e`, until `scripts/migrations/0005-email-log-payload.py` has removed it (section 13.7) |

- **Retries:** a failed send is tried four times in all, and each attempt writes a new document. An e-mail that never goes out leaves four `error` documents, and its event then goes to `event_dead_letters` (section 5.22).
- **Kept** 90 days (D-4).
- **Indexes:**
  - a TTL index on `created_at` of 90 days (7,776,000 seconds);
  - `{to: 1}`, to erase an address when an account is deleted (section 13.3).

### 5.17 `analytics_events` (planned)

- **Today:** nothing writes to the collection. A database from before this release has two indexes on it, `{tutorial_id: 1, timestamp: -1}` and a TTL index on `timestamp` of 63,072,000 seconds (2 years). analytics-svc will create its own (C-5).
- **Design:** the fields follow EngSpec §13.8, with the decision on anonymous readers (D-10). The list of events becomes final when analytics-svc is designed (TAD TQ-6).

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | P | |
| `tutorial_id` | ObjectId | P | |
| `series_id` | ObjectId or null | P | |
| `user_id` | ObjectId or null | P | Signed-in readers only |
| `visitor_id` | uuid | P | A random ID kept in the reader's localStorage (`techlearn_visitor_id`), only after the reader consents (D-10, refined by Security SD-13). It counts unique readers per month (PRD M-4). Without consent the field is absent and the event counts as a visit, so M-4 is undercounted |
| `session_id` | uuid | P | New for each visit (sessionStorage) |
| `event_type` | enum | P | EngSpec's `view`, `scroll`, `quiz_attempt`, `poll_response`, `component_click`, `exit`; plus `part_click` for clicks through to the shop (PRD SHOP-5, M-9) |
| `timestamp` | date | P | |
| `data` | object | P | As the event needs: `read_percentage`, `component_id`, `quiz_score`, `time_on_page_seconds`, `product_id` |

No IP address or user-agent string is stored (C-12).

### 5.18 `audit_log`

Who did what, and when (decision D-3). Built in P2-10.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `at` | date | ✓ | |
| `actor_id` | ObjectId or null | ✓ | Null for the system, for example the nightly purge |
| `actor_role` | string | ✓ | The actor's role at the time; `system` without an actor |
| `action` | string | ✓ | See below |
| `target_type` | enum | ✓ | `tutorial`, `series`, `user`, `settings`, `track`, `font_pairing`, `broker`, `lock`, `asset`, `product` |
| `target_id` | string | ✓ | The target's `_id` as a string, because targets use different ID types. `platform` for the settings; a lock's is its tutorial's |
| `details` | object | ○ | Only the fields that fit the action: `name`, `from_status`, `to_status`, `version_id`, `version_number`, `role`, `role_from`, `role_to`, `changed_fields` (field names only, never a value) |

- `details.name` is what a tutorial, series, track, font pairing, broker or product was called at the time, so that its entries can still be read once it is gone. A person or a file has none: the entry holds only the ID, and the API adds a person's present name when it is read.

Actions:
- **Workflow**, for tutorials and series: `tutorial.submit`, `tutorial.withdraw`, `tutorial.request_changes`, `tutorial.approve`, `tutorial.publish`, `tutorial.push_live`, `tutorial.unpublish`, `tutorial.archive`, `tutorial.unarchive`, `tutorial.delete`, and the same names under `series.`.
- **Users:** `user.invite`, `user.role_change`, `user.activate`, `user.deactivate`, `user.second_factor_reset` (by an admin, or by the command on the server, without an actor), `user.delete`.
- **Platform:** `settings.update`, `theme.update`, `banners.update`; also, under default C-7, `track.*`, `font_pairing.*` and `product.*` for create, update and delete.
- **Live data:** `broker.create`, `broker.update`, `broker.delete`. A password change is recorded as a changed field, never with the value.
- **Operations:** `lock.force_release`, `asset.purge` (both a manual delete for good and the nightly purge).

How it is written:
- Written directly by the service that performs the action, after its own write succeeds, with `techlearn_common.audit`. Entries are only ever inserted (C-7). A change that changes nothing, such as a page sent back as it was, isn't recorded.
- A write that fails is tried three times. If it still fails, the action stands and the whole entry goes into the service's log as `audit_write_failed`, at level error, from which it can be put back by hand.
- The owner is tutorial-svc, which serves `GET /api/v1/audit-log` for the admin audit page. No route changes or deletes an entry.

Indexes, created by tutorial-svc:
- a TTL index on `at` of 2 years;
- `{target_type: 1, target_id: 1, at: -1}`;
- `{action: 1, at: -1}`;
- `{actor_id: 1, at: -1}`.

It replaces `notifications` as the source for PRD PUB-7, and gives metric M-2 the time of every status change.

### 5.19 `poll_votes` (decision D-7)

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | P | |
| `tutorial_id` | ObjectId | P | |
| `block_id` | string | P | The poll block |
| `user_id` | ObjectId | P | |
| `option_ids` | array of string | P | One option, unless the poll allows several |
| `created_at` | date | P | |

- **Indexes:** `{tutorial_id: 1, block_id: 1, user_id: 1}` unique, and `{user_id: 1}` for deleting an account.
- **The first vote is final.** The unique index refuses a second vote (`409`).
- **Totals:** counted per option with an aggregation on that index, and cached in Redis for 30 seconds. A reader's own vote is added to an older count, so it never seems lost.
- **Who sees the totals** depends on the poll's `results_visibility` (section 6.3): everyone, those who have voted, or nobody. The server applies it.
- If the author later removes an option, its votes are not shown. They stay with an option that is moved or reworded.
- Only signed-in learners vote (PRD LRN-5), and only in a published tutorial.

### 5.20 `series` and `series_versions`

Decision D-6. Built in #83, not deployed yet. Series are stored the way tutorials are. A `series` document holds the identity, status and pointers. Each save of the series page is a snapshot in `series_versions`, and readers get the published snapshot ([ADR-0008](adr/0008-versions-as-snapshots-publish-by-pointer.md), [ADR-0009](adr/0009-publish-the-reviewed-version.md)). The owner is tutorial-svc; this answers TAD question TQ-5.

`series`:

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `slug` | string | ✓ | Unique; never changes |
| `author_id` | ObjectId | ✓ | Unlike `tutorials.author_id`, which is a string |
| `status` | enum | ✓ | The same five values as tutorials |
| `published_version_id` | ObjectId or null | ✓ | → `series_versions` |
| `published_at` | date or null | ✓ | |
| `workflow` | object | ✓ | Empty until the first submit; then `submitted_at`, `submitted_by`, `review_version_id`, `approved_at`, `approved_by`, `approved_own` (as for tutorials), `approved_version_id` |
| `listing` | object or null | ✓ | A copy of the published snapshot's `title`, `summary`, `cover_asset_id`, `difficulty` and `track_id`, plus `category` (the track's name, for search's track filter; a track rename rewrites it), `tutorial_ids` (the published order, to find a tutorial's series) and `tutorial_count`. Written on publish and push-live; used for lists, search (PRD SER-4) and the series bar (SER-2) |
| `created_at`, `updated_at` | date | ✓ | |

Indexes, made by tutorial-svc at start-up (`db/indexes.py`): `{slug: 1}` unique; `{status: 1, published_at: -1}`; `{"listing.track_id": 1}`; `{"listing.tutorial_ids": 1}`; `{author_id: 1}`; a text index `series_text` on `listing.title` and `listing.summary`, which search-svc reads.

`series_versions`:

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `series_id` | ObjectId | ✓ | → `series` |
| `version_number` | int | ✓ | Unique per series |
| `created_at`, `created_by` | date; ObjectId | ✓ | |
| `label` | string or null | ✓ | |
| `pinned_by`, `pins_tracked` | array of enum; bool | ✓; ○ | As in `versions`. On a version without `pins_tracked`, `pinned_by` is `[]` whatever happened to it |
| `content.title`, `content.summary`, `content.what_you_build` | string | ✓ | The summary and what readers build may be empty in a draft; submitting needs a title, a summary and one tutorial |
| `content.cover_asset_id` | uuid or null | ✓ | Optional |
| `content.difficulty` | string or null | ✓ | |
| `content.track_id` | ObjectId or null | ✓ | |
| `content.items[]` | object | ✓ | In order: `tutorial_id` and `title`. The title is copied when the snapshot is saved, so a "coming soon" entry shows only reviewed text (PRD SER-5) |

- **Total time** (PRD SER-1) is added up from the tutorials' `metadata.read_time_minutes` when the page is shown; it isn't stored.
- **Membership:** `tutorials.series_id` is the only record of which series a tutorial is in.
  - Adding a tutorial sets it only if it is empty (a conditional update), so a tutorial can't join two series (SER-7). A save that fails gives back what it claimed.
  - A series gives a tutorial back (sets `series_id` to null) only when neither its latest version nor the version that may still reach readers lists it: the one under review, the approved one or the published one, depending on the status. Pins from earlier rounds don't count.
  - The order of the tutorials, and what readers see, come from the published snapshot. A part whose tutorial is archived or deleted is left out of the page; one that isn't published is "coming soon" under the title in the snapshot.
  - Archiving a series (admins; final) gives its tutorials back, and it can't be saved any more. Deleting a series (admins; archived ones only) deletes its versions.
  - Push-live takes only the latest version, whose tutorials are all claimed by the series.
- **Saving** uses an optimistic check, not an editing lock: the save names the version it started from, and is refused (409) if another save came first. Series pages are small forms (C-10).
- **Retention and deletion** follow the same rules as tutorials (sections 13.2 and 13.4).

### 5.21 `series_follows` and `user_badges` (planned)

`series_follows` (PRD SER-13):
- Fields: `user_id`, `series_id`, `created_at`.
- Indexes: `{user_id: 1, series_id: 1}` unique; `{series_id: 1}`, to find who to notify.

`user_badges` (PRD SER-12):
- Fields: `user_id`, `series_id`, `series_title` (copied when the badge is earned), `tutorial_count` (the number of published tutorials in the series at that moment), `earned_at`.
- Index: `{user_id: 1, series_id: 1}` unique.
- A badge is kept when tutorials are added to the series later, and when the series is deleted.

### 5.22 `event_outbox`, `event_dead_letters` and `handled_events`

Kafka's fallbacks, added by `07cb12e` (TAD RISK-14). Every service uses them, through the shared producer and consumer (`techlearn_common.events` and `.consumer`, configured in `kafka/producer.py` and `kafka/consumer.py`), and creates their indexes. They hold whole events, so they can hold one-time codes and invitation links (DATA-22).

`event_outbox` holds an event that Kafka didn't accept within 5 seconds.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `topic` | string | ✓ | |
| `payload` | object | ✓ | The whole event |
| `created_at` | date | ✓ | |
| `next_attempt_at` | date | ✓ | When it may next be sent. Taking an entry moves it 60 seconds ahead (a lease), so two workers never send it at once |
| `attempts` | int | ✓ | |

- Written by any service's `publish()`, and by asset-svc's Celery worker.
- Every 15 seconds, each worker of each service sends the due entries, oldest first, whichever service wrote them, and deletes each one once Kafka has it. An entry can be sent twice if a worker stops in between.
- Index: `{next_attempt_at: 1, created_at: 1}`.
- Normally empty. It grows only while Kafka is down, and nothing expires its entries.

`event_dead_letters` holds an event whose handler still failed after three retries, 1, 5 and 15 seconds apart.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | ObjectId | ✓ | |
| `group_id` | string | ✓ | The consuming service: `notif-svc`, `search-svc` or `tutorial-svc` |
| `topic`, `partition`, `offset` | string; int; int | ✓ | Where the event was in Kafka |
| `payload` | object | ✓ | The whole event |
| `error` | string | ✓ | The last error |
| `failed_at` | date | ✓ | |

- Index: `{failed_at: -1}`.
- Kept for ever, and nothing sends them again. Recommended: a TTL index of 30 days, and no code or link kept for `email.*` topics (DATA-22).

`handled_events` holds the ID of each event a service has handled, so that it drops a repeat (decision A-3 of the [API contract](api/README.md)).

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | string | ✓ | `{group_id}:{event_id}`: each consuming service handles an event once |
| `handled_at` | date | ✓ | |

- Written by the shared consumer after the handler has finished. It holds nothing about a person.
- Index: a TTL index on `handled_at` of 14 days. Kafka keeps an event for 7.

### 5.23 `simulation_sites`

One document: the sites a simulation block may show (Security model SD-7).

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | string | ✓ | `"allow_list"` |
| `sites` | string[] | ✓ | Host names, lower case, sorted, at most 100. An address is allowed when its host is one of them or a subdomain of one |
| `updated_at` | date | ✓ | |
| `updated_by` | ObjectId | ✓ | → `users` |

- **Missing document:** until an admin first saves the list, a built-in list of common simulation sites applies (`services/tutorial-svc/utils/simulation_sites.py`). An empty `sites` refuses every simulation.
- **Access:** anyone signed in can read it; admins write. Saving or restoring a page tree reads it.

### 5.24 `sessions`

One document per sign-in ([ADR-0030](adr/0030-session-records-and-short-access-tokens.md)). auth-svc creates it at sign-in, sign-up and an accepted invitation, and changes it at each refresh. auth-svc and user-svc end it, both through `techlearn_common.sessions`.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | string | ✓ | 32 random hexadecimal characters; `sid` in the access token |
| `user_id` | string | ✓ | The person's `users._id`, as in the access token; text until a later release (3.2) |
| `family_hash` | string | ✓ | SHA-256 of the part of the refresh token that never changes |
| `token_hash` | string | ✓ | SHA-256 of the part that changes at every refresh: the current one |
| `previous_hash` | string or null | ✓ | The one replaced last; for 30 seconds it gets the same replacement |
| `rotation_salt` | string | ✓ | The key that computes the next secret from the current one |
| `created_at` | date | ✓ | The sign-in |
| `last_used` | date | ✓ | The last refresh. After 7 days without one the session is over |
| `expires_at` | date | ✓ | 30 days after `created_at`; never moved |
| `device` | string | ✓ | Browser and system in words, such as "Firefox on Windows". The full User-Agent isn't kept |
| `ended_at` | date or null | ✓ | When it was ended; null while it is open |
| `end_reason` | string or null | ✓ | `signed_out`, `signed_out_everywhere`, `password_reset`, `replayed`, `account_inactive`, `role_changed`, `deactivated`, `account_deleted`, `second_factor_on` (the person turned two-step sign-in on or changed the app elsewhere), `second_factor_reset`, `second_factor_required` (an admin's or editor's session that began without a second step) |
| `second_factor` | bool | ○ | True when the sign-in finished with a second step (ADR-0031). Missing on sessions from before it: read as false |

- No usable token is stored: only hashes, and a salt that is worth nothing without the current secret.
- Indexes: `{user_id: 1, ended_at: 1}`; `{expires_at: 1}`, a TTL index that deletes the record when its 30 days are over, ended or not.

### 5.25 `scheduled_jobs`

One document per nightly job, made by tutorial-svc at start-up. It lets one worker of many do each night's run.

| Field | Type | Req. | Notes |
|---|---|---|---|
| `_id` | string | ✓ | The job's name. Today only `version-retention` (section 13.2) |
| `next_run_at` | date | ✓ | The worker that moves this on, in one update, does the run |
| `last_started_at`, `last_finished_at` | date | ○ | A start without a later finish is a run that failed; the log says why |
| `last_result` | object | ○ | How many versions it deleted, by collection |

---

## 6. The page tree

A tutorial's content: blocks on a 12-column grid, stored as JSON in `versions.page_tree` ([ADR-0006](adr/0006-page-content-as-json-page-tree.md)).

### 6.1 Shape

```json
{
  "schema_version": "1.8",
  "canvas_max_width": "1200px",
  "layout": [
    {
      "id": "b_k3x9",
      "type": "heading",
      "grid": { "x": 0, "y": 0, "w": 12, "h": 1 },
      "display_order": 0,
      "visible": true,
      "style": { "color": "#202124" },
      "props": { "text": "Wiring the BME280", "level": "h2" },
      "children": []
    },
    {
      "id": "b_t71q",
      "type": "tabs",
      "grid": { "x": 0, "y": 1, "w": 12, "h": 6 },
      "display_order": 1,
      "visible": true,
      "props": {
        "tabs": [
          { "id": "tab_a", "label": "ESP32", "align": "start", "blockIds": ["b_c001"] },
          { "id": "tab_b", "label": "Pico W", "align": "start", "blockIds": [] }
        ],
        "default_tab": 0
      },
      "children": [
        {
          "id": "b_c001", "type": "code_block",
          "grid": { "x": 0, "y": 0, "w": 12, "h": 4 },
          "display_order": 0, "visible": true,
          "props": { "language": "cpp", "code": "Wire.begin();" },
          "children": []
        }
      ]
    }
  ]
}
```

| Field | Type | Req. | Notes |
|---|---|---|---|
| `schema_version` | string | ✓ | Currently `"1.8"` (section 6.6). The server accepts any string. For a tutorial with no saved version, it returns `"1.0"` |
| `canvas_max_width` | string | ○ | A CSS length |
| `layout` | array of block | ✓ | The top-level blocks |

The server stores only these three keys. It reads the save request's `_save_type` and `_label` (section 5.5) and stores them in the version, not in the tree; any other top-level key is dropped on save.

### 6.2 Block

| Field | Type | Req. | Notes |
|---|---|---|---|
| `id` | string | ✓ | Not empty. Unique within the tree by convention, but not checked. Learners' records refer to it (section 6.4) |
| `type` | string | ✓ | One of `KNOWN_BLOCK_TYPES` in `services/tutorial-svc/models/page_tree.py` (section 6.3) |
| `grid.x`, `grid.y` | int | ✓ | 0 or more: column and row on the 12-column grid |
| `grid.w` | int | ✓ | 1–12 |
| `grid.h` | int | ✓ | 1 or more |
| `display_order` | int | ✓ | 0 or more. The reading order, used when a phone shows the grid as one column |
| `visible` | bool | ○ | Default true |
| `style` | object or null | ○ | Overrides for this block: about 45 CSS properties as strings (`BlockStyle` in `frontend/src/types/tutorial.ts`), covering size, font, colour, background, borders and radii, padding, margin and flex layout. Any other name is left out on save (`models/block_style.py`) |
| `props` | object | ○ | Depends on the type (section 6.3). Default `{}`. Stored as sent; every prop is optional |
| `children` | array of block | ○ | Default `[]`. Used by `tabs` and `accordion`, which assign each child to a tab or item through `blockIds` |

### 6.3 Block types

The full prop types are in `frontend/src/types/blocks/` (`index.ts`, `hero.ts`, `textConfig.ts`).
- **Backend:** ✗ means the backend doesn't accept the type, so saving a tree that contains it fails with 422 (PRD BLK-1). P means planned.
- **Searched:** the props that search-svc indexes (`TEXT_BEARING_PROPS` in `services/search-svc/kafka/extract.py`). It walks child blocks too.

| Type | Backend | Main props | Searched |
|---|---|---|---|
| **Content** | | | |
| `hero` | ✓ | `title`, `subtitle`; a badge (`badgeText` and its styling); a call to action (`cta_label`, `cta_url`, `cta_newTab`); a background (`bgType`: solid, gradient, image or video; `bgImage`, `bgVideoAssetId`, `bgVideoPosterAssetId`, gradient stops); a side image (`sideImageAssetId` and its placement); `titleConfig` and `subtitleConfig` (text configuration, `textConfig.ts`); about 60 layout and border props | `title`, `subtitle` |
| `section_heading` | ✓ | `number`, `text`, `level` (h2–h4) | No |
| `heading` | ✓ | `text`, `level` (h1–h6), `alignment` | `text` |
| `paragraph` | ✓ | `text`, `alignment` | `text` |
| `callout` | ✓ | `variant` (note, info, warning, danger, success, tip), `header`, `body` | No |
| `note` | ✓ | `variant`, `badge`, `subtitle`, `body` | No |
| `image` | ✓ | `src`, `alt`, `caption`, `width`, `height`, `fit`, `rounded` | No |
| `video` | ✓ | `sourceType` (external or asset), `embedUrl`, `assetSrc`, `caption`, `autoplay`, `controls`, `loop`, `muted` | No |
| `table` | ✓ | `caption`; `columns[]` (`key`, `label`, `width`, `align`, `sortable`); `rows[]` (objects keyed by column); display options | No |
| `pdf_viewer` | ✓ | `assetId`, `src`, `initialPage`, `height`, `fillContainer`, `zoom`, `showToolbar`, `allowDownload`, `caption` | No |
| `download` | ✓ | `assetId`, `src`, `label`, `description`, `filename`, `sizeHint` | No |
| `carousel` | ✗ | `slides[]` (`id`, `assetId`, `src`, `alt`, `caption`, `overlayEnabled`, `authorName`, `authorSubtitle`, `avatarAssetId`); `direction`, `carouselHeight`; arrows, dots and a progress bar; `cycle`, `interval` | No |
| `button` | ✓ | `label`, `action_type` (url, download or scroll), `url` (for `scroll`: the ID of a block of the same page), `new_tab`, `variant`, `color`, `size`, `rounded`, `icon_start`, `icon_end`, `block`, `alignment`, `elevation` | No |
| **Technical** | | | |
| `code_block` | ✓ | `language`, `theme`, `code`, `filename`, `highlightLines`, `lineHeight`, `fontSize`, `lineNumbers`, `showCopy`, `wrap` | `code` |
| `annotated_code` | ✗ | `code`, `language`, `filename`, `theme`, `line_numbers`; `annotations[]` (`id`, `line_start`, `line_end`, `label`, `description`, `color`); `annotation_style`, `line_height` | No |
| `mermaid` | ✓ | `diagram_source`, `caption`, `theme` | No |
| `math_equation` | ✓ | `latex_source`, `display_mode`, `caption` | No |
| `html_embed` | ✓ | `html`, `css`, `js`, `height`. Always runs in a sandboxed frame (`allow-scripts`); a `sandbox` prop saved by older builders is ignored | No |
| `serial_monitor` | ✓ | `lines[]` (`id`, `text`, `delay_ms`, `color`); `baud_rate`; typing delays; `typewriter`, `cursor_style`, `loop`, `auto_play`, `show_toolbar`, `height`, `theme`, `font_size` | No |
| `comparison_table` | ✗ | `title`, `title_text_config`; `columns[]` (`id`, `label`, `subtitle`, `image_asset_id`, `badge`, `badge_color`); `rows[]` (`id`, `label`, `unit`, and `cells[]` of `value` and `highlight`); display options | No |
| `image_hotspot` | ✗ | `asset_id`, `src`, `alt`; `pins[]` (`id`; `x` and `y` as a percentage of the image; `label`, `description`, `color`, `image_asset_id`); `pin_style`, `tooltip_side`, `tooltip_text_config` | No |
| **Interactive** | | | |
| `quiz` | ✓ | `title`, `pass_score`, `show_answers`, `retry`, `randomise`; `questions[]` (`id`, `question_text`, `type` (single or multiple; with multiple, all the right options and no other), `options[]` of `id`, `text` and `correct`, `explanation`) | `questions`: each question's string values, IDs included; option texts are missed |
| `poll` | ✓ | `question`, `options` (strings, at most 50), `choices[]` (`id`, `text`: the same options with their IDs), `multiple`, `results_visibility` (`everyone`, `voters` or `nobody`), `show_results_after` (for the previous release). An option without an ID has `o1`, `o2` … by its place; both sides are held to that by `tests/contracts/poll-options.json`. Planned in 1.9: `options[]` of `id` and `text` | No |
| `flashcard_deck` | ✗ | `cards[]` (`id`, `front`, `back`, `hint`, `tag`); `title`, `shuffle`, `show_progress`, `show_tags` | No |
| `procedure` | ✓ | `title`; `steps[]` (`id`, `title`, `body`, `callout_type`, `callout_text`, `image_asset_id`, `image_caption`); numbering and connector styling; `allow_check_off`, `require_in_order`, `show_progress`, `persist_progress` | No |
| `tabs` | ✓ | `tabs[]` (`id`, `label`, `align`, `blockIds`); `default_tab`, `tab_style`, `min_height` | No |
| `accordion` | ✓ | `items[]` (`id`, `title`, `align`, `blockIds`); `multiple`, `default_open` | No |
| `timeline` | ✓ | `events[]` (`id`, `title`, `body`, `opposite`, dot styling, `icon`); `direction`, `side`, `align`, `density`; line and card styling | `events`: every string value, colours and icon names included |
| **Live data** | | | |
| `mqtt_chart` | ✓ | `brokerId`, `topic`, `chartType`, `windowSeconds`, `yLabel`, `title`; `thresholds[]` (`value`, `color`, `label`) | No |
| `mqtt_value` | ✓ | `brokerId`, `topic`, `label`, `unit`, `decimals`, `thresholds[]` | No |
| `mqtt_gauge` | ✓ | `brokerId`, `topic`, `label`, `unit`, `min`, `max`, `decimals`, `colorLow`, `colorMid`, `colorHigh` | No |
| `sensor_feed` | ✓ | `brokerId`, `topics`, `displayMode`, `maxMessages`, `showTimestamps` | No |
| **Simulations** | | | |
| `sim_electronics`, `sim_physics`, `sim_embedded`, `sim_signal`, `sim_weather`, `sim_control` | ✓ | `src` (the frame's URL, https only; older blocks may have `embed_src`, which the viewer also reads), `title` (names the frame), `height` (`"640px"`, 200 to 1200, 480 when unset), `allowFullscreen` (default `true`: the frame may go fullscreen). The block's own type is the simulation type; older blocks may carry an unread `type` prop. The frame is sandboxed (`allow-scripts allow-forms`) | No |
| **Planned** | | | |
| `parts_list` | P | `title`; `items[]` (`id`, `product_id`, `quantity` of 1 or more, `note`); `show_prices` (D-9) | No |
| 3D viewer (name to be set) | P | A GLB asset ID, camera, auto-rotation, background, hotspots ([ADR-0026](adr/0026-3d-viewer-and-map-blocks.md)) | No |
| Map (name to be set) | P | The initial centre and zoom; markers with popups ([ADR-0026](adr/0026-3d-viewer-and-map-blocks.md)) | No |

Search leaves out callouts, notes, section headings, tables and most other text (PRD READ-4).

### 6.4 References from inside a page tree

| To | Props | Checked? |
|---|---|---|
| Assets | By ID: `assetId`, `asset_id`, `image_asset_id`, `avatarAssetId`, `bgVideoAssetId`, `bgVideoPosterAssetId`, `sideImageAssetId`. By URL (`/media/{id}`, a CDN URL, or any outside URL): `src`, `assetSrc`, `bgImage` | No. Planned: gathered into `versions.asset_ids` on save (C-6) |
| Brokers | `brokerId`, with `topic` or `topics`; → `mqtt_brokers._id` | No. A deleted broker leaves blocks that show nothing |
| Products | `parts_list.items[].product_id`; → `shop_products._id` (planned) | Planned: checked on save |
| Other blocks | `tabs[].blockIds` and `items[].blockIds`; → `children[].id` | No |
| Learners' records | `progress.quiz_results[].quiz_block_id`; `flashcard_results[].block_id` and card IDs; `procedure_results[].block_id` and step IDs; `last_block_id`; `poll_votes.block_id` and option IDs | No. A block that is deleted and added again gets a new ID, which detaches learners' results |
| Outside sites | `video.embedUrl` (YouTube, Vimeo), simulation `src`, `button.url`, `hero.cta_url`, `html_embed` | No |

### 6.5 Validation on save

`PUT /tutorials/{id}/page-tree` checks the body with `page_tree.py`:
- the shape of each block, including child blocks;
- the grid ranges;
- that block IDs aren't empty;
- that `type` is one of `KNOWN_BLOCK_TYPES` (33 types).

It leaves out what `style` may not set, and checks only the names, addresses and element names in `props`. A page nested more than 150 levels deep, or too large for MongoDB's 16 MB per document, is refused with a 422; nginx refuses a save over 2 MB before that, with a 413. The frontend knows 38 types, and the 5 marked ✗ in section 6.3 are refused.

### 6.6 Schema versions and migrations

**How migrations run.** When the builder loads a tree (from the server or from IndexedDB), `frontend/src/utils/blockMigrations.ts` upgrades it, and the next save stores it at the current version. Each step changes a prop only if the old prop is there and the new one isn't. The exception is 1.5 → 1.6, which rebuilds the accordion items that have no `blockIds`. After the steps, whatever the version, `image`, `video` and `code_block` get today's names back (`asset_id`, `source_type`, `embed_url`, `line_numbers`, `copy_button`, `highlight_lines`, `line_height`), in `children` too: the first step renamed them until 0.15.0, and pages were saved like that. A tree in today's shape under an older number must come through unchanged: the pages written by `seed_tutorials.py` and `home_tracks_2026_12.py` until 0.15.0 say 1.0.

| From → to | Changes |
|---|---|
| 1.0 → 1.1 | `math_equation`: `latex` → `latex_source`; `displayMode` or `display` → `display_mode`. `mermaid`: `diagram` → `diagram_source`. MQTT blocks: `broker_id` → `brokerId`, `chart_type` → `chartType`, `window_seconds` → `windowSeconds`, `decimal_places` → `decimals`, `display_mode` → `displayMode` |
| 1.1 → 1.2 | `quiz`: `passScore` → `pass_score`, `showAnswers` → `show_answers`, `allowRetry` → `retry` |
| 1.2 → 1.3 | `hero`: the flat `titleStyle` and `subtitleStyle` become `titleConfig` and `subtitleConfig` (text configuration) |
| 1.3 → 1.4 | `poll`: `showResults` → `show_results_after` |
| 1.4 → 1.5 | `tabs`: `tab_labels` → `tabs[]` (`id`, `label`, `align`, `blockIds`); `defaultTab` → `default_tab`; `tabStyle` → `tab_style`; `children_map` dropped |
| 1.5 → 1.6 | `accordion`: items become `{id, title, align, blockIds}`, and an item's old text becomes a paragraph block; `defaultOpen` → `default_open` (emptied); `flush` dropped |
| 1.6 → 1.7 | `timeline`: `layout` → `side`; `connectorStyle` and `showDots` dropped; event `color` → `dot_color`, `date` → `opposite`, `description` → `body` |
| 1.7 → 1.8 | `button`: `actionType` → `action_type`, `newTab` → `new_tab`, `icon` → `icon_start`; `style` → `variant` and `color`; sizes `sm`, `md`, `lg` → `small`, `default`, `large` |
| Planned: 1.8 → 1.9 | `poll`: `options` and `choices` become one list of `{id, text}`; `show_results_after` goes (C-9). It waits a release: release 0.14.0 shows options as texts, and empties accordions in a tree whose version it doesn't know. This release reads the new form already |

Gaps (DATA-10):
- The steps upgrade only the top-level `layout`, never `children`.
- The viewer doesn't migrate: readers get the stored tree exactly as it was saved.
- The server doesn't know the current version.
- A tree without a version, or with an unknown one, runs every step. One of a later version than the builder knows is left as it is.

---

## 7. Redis keys

Since `07cb12e` there are two Redis instances ([ADR-0027](adr/0027-separate-durable-and-cache-redis.md)):
- **Durable** (`redis`): never evicts, and writes an append-only file every second. When it is full, writes fail.
- **Cache** (`redis-cache`): evicts the least recently used keys when full, and keeps nothing across a restart.

Which instance each service uses:
- auth-svc, and asset-svc with its Celery worker: durable only.
- tutorial-svc: durable for locks and socket tickets, cache for everything else.
- settings-svc, shop-svc, mqtt-svc and Kong: cache only.
- user-svc, search-svc and notif-svc: none.

Each signs in as its own user, which may use its own keys only ([ADR-0033](adr/0033-a-user-for-each-service-on-redis-and-kafka.md)). A new key needs a line in `redis/redis.users` or `redis/redis-cache.users` as well as one in this table.

| Key | Instance | Owner | Value | Expires |
|---|---|---|---|---|
| `lock:tutorial:{tutorial_id}` | Durable | tutorial-svc | JSON: `locked_by_id`, `locked_by_name`, `since` (ISO string) | 600 s, renewed by the builder's heartbeat every 5 minutes |
| `ws_ticket:{ticket}` | Durable | tutorial-svc | JSON: `user_id`, `role`, `session_id`. Opens one WebSocket | 30 s |
| `login_rl:{ip}` | Durable | auth-svc | Counter; refuses after 5 a minute | 60 s |
| `login_fail:{user_id}:{ip}` | Durable | auth-svc | Counter of wrong passwords and wrong second-step codes; locks the account from that address at 10 | 900 s |
| `mfa_challenge:{sha256 of token}` | Durable | auth-svc | JSON: `kind` (`code`, `setup`, `change`), `user_id`, `session_id`, a hash of the password hash, the new app's encrypted secret for a setup. The second step of a sign-in or a setup; deleted when used (ADR-0031) | 300 s (`code`), 900 s (setup) |
| `mfa_challenge_tries:{sha256 of token}` | Durable | auth-svc | Counter; the challenge ends at 5 (`code`) or 10 (setup) | As the challenge |
| `mfa_code_fail:{user_id}` | Durable | auth-svc | Counter of wrong app codes from any address; at 20 app codes are refused, recovery codes still work. Deleted when a new app is set up or reset | 4 h |
| `reg_pending:{email}` | Durable | auth-svc | JSON: `username`, `email`, `hashed_password` | 300 s |
| `reg_otp:{email}`, `reg_otp_attempts:{email}` | Durable | auth-svc | The 8-digit code in plain text; a counter (limit 10) | 300 s |
| `pwd_otp:{email}`, `pwd_otp_attempts:{email}` | Durable | auth-svc | The 8-digit code in plain text; a counter (limit 10) | 900 s |
| `pwd_reset_tkn:{token}` | Durable | auth-svc | The e-mail address | 600 s |
| `assets:quota:used_bytes`, `assets:quota:user:{user_id}` | Durable | asset-svc | Bytes in use: everyone's; one uploader's | 60 s |
| `rl:{method}:{path}:{user_id}` | Durable | asset-svc | Counter per signed-in user: 20 uploads or 120 list requests a minute | 60 s |
| `sse_token:{uuid}` | Durable | asset-svc | `{user_id}:{role}:{asset_id}`; usable once | 30 s |
| `celery` (a list), `celery-task-meta-{task_id}`, `_kombu.*`, `unacked*` | Durable | asset-svc and its worker | The video job queue; task results | Results 24 h |
| `tutorials:published:{md5}` | Cache | tutorial-svc | Cached published lists | 60 s |
| `cache:theme`, `cache:banners` | Cache | settings-svc | Cached theme; banners | 3600 s; 300 s |
| `shop:products:{hash}`, `shop:categories`, `shop:warehouse` | Cache | shop-svc | Cached lists and counts | 60 s, 60 s, 30 s |
| `mqtt:latest:{broker_id}:{topic}` | Cache | mqtt-svc | The latest payload as text | 3600 s |
| `mqtt:tail` | Cache | mqtt-svc | A list of the 200 latest message envelopes | None |
| `mqtt:subscriber:leader` | Cache | mqtt-svc | Which worker runs the MQTT subscriber; renewed while that worker lives | 30 s |
| `mqtt:bridge:{id}:state`, `:topics`, `:throughput_pm` | Cache | mqtt-svc | `connected`, `reconnecting`, `disconnected`, `invalid_url`, `refused_address` or `idle` (no topic in use); counters | 60–300 s; 24 h; 60 s |
| `mqtt:topics:rev` | Cache | tutorial-svc | A counter, raised when the topics in use may have changed; mqtt-svc then rebuilds its list | None |
| `mqtt:topics:requested` | Cache | tutorial-svc | A sorted set of the broker and topic pairs authors, editors and admins opened, by time; mqtt-svc drops those older than 6 hours | None |
| Kong rate-limiting counters | Cache | Kong | Per route, client address and window | The window |
| `poll:results:{tutorial_id}:{block_id}` | Cache | tutorial-svc | A published poll's options, setting and vote counts | 30 s |

`07cb12e` removed `mqtt:dedup:*`, which a single subscriber no longer needs, and the `mqtt:internal:*` keys that the admin page read but nothing wrote.

| Pub/sub channel | Instance | Publisher | Message |
|---|---|---|---|
| `notifications:{user_id}` | Cache | tutorial-svc | JSON: `type`, `event`, `tutorial_id`, `message`, `created_at` |
| `notifications:role:{role}` | Cache | tutorial-svc | The same, for every signed-in user with that role |
| `ws:hub:keepalive` | Cache | tutorial-svc | Nothing: each worker subscribes to it so that its one subscription is never empty |
| `mqtt:{broker_id}:{topic}` | Cache | mqtt-svc | JSON: `broker_id`, `topic`, `value`, `ts` |
| `asset:{asset_id}:progress` | Durable | Celery worker | JSON: `status`, `progress`, and `error` on failure |

Client addresses in keys: since `07cb12e`, nginx takes the visitor's address from the edge proxy's `X-Forwarded-For`, and Kong trusts nginx's `X-Real-IP`. Per-IP keys and counters therefore hold each visitor's own address (DATA-2).

Sensitive values: one-time codes in plain text and pending sign-ups' password hashes. Both are in the durable instance, whose append-only file keeps them on disk (DATA-18). Neither instance has a password; both can be reached only inside the Docker network.

---

## 8. Files

### 8.1 Layout

With the local backend (the default), files are on two volumes mounted in asset-svc and its Celery worker and scheduler:

| File | Path inside the containers |
|---|---|
| Image, original | `/var/techlearn/assets/images/originals/{id}{ext}` |
| Image, optimised | `/var/techlearn/assets/images/optimized/{id}.webp`: at most 1920 × 1920, quality 85, metadata removed |
| Image, thumbnail | `/var/techlearn/assets/images/thumbnails/{id}.webp`: at most 200 × 200 |
| PDF | `/var/techlearn/assets/pdfs/originals/{id}{ext}` |
| PDF, thumbnail | `/var/techlearn/assets/pdfs/thumbnails/{id}.webp` |
| Video, original | `/var/techlearn/videos/videos/originals/{id}{ext}`. The key's `videos/` prefix is repeated under the volume's mount point |
| Video, transcoded | `/var/techlearn/videos/transcoded/{id}.mp4` |
| Video, thumbnail | `/var/techlearn/videos/thumbnails/{id}.jpg` |

- **Volumes:** `/var/techlearn/assets` is the `techlearn_assets` volume, and `/var/techlearn/videos` is `techlearn_videos`.
- **S3/R2:** the backend stores object keys without the mount point (`images/originals/{id}{ext}`, `videos/transcoded/{id}.mp4`, …).
- **Moving to R2** ([ADR-0015](adr/0015-pluggable-file-storage.md)) means copying the files and rewriting the four path fields and `sized_paths` in `assets`. The documents store absolute local paths, so this is a data migration.

### 8.2 Serving

- **`GET /media/{id}`**, for everyone:
  - No sign-in is needed. Any asset that isn't in the trash is served, whether or not a published tutorial uses it.
  - Headers: `Cache-Control: public, max-age=31536000, immutable`, and an ETag equal to the ID (with `-w640`, `-w960` or `-w1920` for those variants).
  - `?variant=`:
    - images: `optimized` (the default), or `w640`, `w960` and `w1920`, copies at most that wide, made on the first request and kept in `sized_paths`. `original` gives the optimised copy too;
    - videos: the transcoded file (404 until it exists), or `thumbnail`;
    - PDFs: the original, or `thumbnail`, its first page.
- **`GET /api/v1/assets/{id}/serve`:** the same files, signed in, for the uploader, editors and admins. Here `original` is an image as it was uploaded, and a video that isn't converted yet is given as it was uploaded.
- **Decided** (D-13): `/media/{id}` stays public for every file not in the trash, including files that only unpublished tutorials use. The IDs are random UUIDs and can't be guessed, so only someone who has the link can fetch a file. To be revisited if private or paid content is ever added.

### 8.3 De-duplication

1. Each upload is hashed (SHA-256).
2. If an asset that isn't in the trash has the same hash, no file is stored. Instead, a new asset document is created that points at the same four files. The two uploaders can be different people. A video that isn't converted yet, or whose conversion failed, is converted again for the new document, which starts as `pending`: the first one's job updates only its own document.
3. Before a file is deleted, asset-svc looks for any other asset document, live or in the trash, that holds the same path, and keeps the file if there is one (DATA-1, `utils/storage_refs.py`).

### 8.4 Trash and purge

- **Move to the trash** (editors and admins; authors for their own uploads): sets `deleted_at` and `deleted_by`.
  - It is refused with 409 while the file is in use: when its ID is in a tutorial, a kept version, a series, a track, a product the shop shows or the site's settings (`services/usage.py`). Editors and admins are also stopped by `asset_refs`, which can know of a page that isn't saved yet, and can go on with `force=true`.
  - A bulk move to the trash, for up to 200 assets, skips that check.
- **Restore** (admins): clears `deleted_at` and `deleted_by`.
- **Delete for good** (admins, from the trash only): removes the document, its `asset_refs` and the files no other document holds.
- **Nightly purge** (Celery beat at 03:00 UTC): does the same for every asset trashed more than 7 days ago.
- **Every 15 minutes:** videos still `pending` 15 minutes after upload are queued again.

---

## 9. Browser storage

| Name | Kind | Holds | Written | Cleared |
|---|---|---|---|---|
| `builder_idb`, store `builder_sessions` (key `tutorialId`) | IndexedDB, version 1 | `tutorialId` (`<user id>:<tutorial id>`, so that people who share a browser don't get each other's work; the tutorial's ID alone in copies made before 2026-12-28), `pageTree`, `undoStack` and `redoStack` (up to 50 trees each), `savedAt`, and `syncedAt` (null while there are unsaved changes) | On every change in the builder | When the page is saved, and when the author discards recovered work. Signing out deletes the copies of saved pages that older versions left; unsaved work stays, for its author only. Up to about 10 MB per tutorial |
| `techlearn_progress` | localStorage | `{"<tutorial id>": {read_percentage, last_block_id, time_spent_seconds, last_accessed}}` | Every 15 seconds while reading, and on leaving a tutorial, for everyone | Never by the app; not tied to a user (DATA-19). Decided: cleared once copied to an account (D-12, section 5.7) |
| `techlearn_shop_cart` | localStorage | `{"<sku>": quantity}`. An empty cart starts with two sample items | On every change | Never by the app |
| `techlearn_visitor_id` (planned) | localStorage | A random UUID (D-10) | After the reader consents (SD-13) | When the reader clears the site's data or withdraws consent; replaced with a new ID after 13 months |
| `techlearn_consent` (planned) | localStorage | The reader's choice about the visitor ID (`granted` or `denied`) and the date it was made (SD-13) | When the reader chooses | When the reader clears the site's data or changes the choice |
| `techlearn_session_id` (planned) | sessionStorage | A random UUID per visit | First page of a visit | When the tab closes |
| `refresh_token` | Cookie: httponly, `Secure`, `SameSite=Strict` | The refresh JWT | Sign-in, sign-up, each refresh | Sign-out; expires after 7 days |
| Access token | Memory (Pinia) | The access JWT | Sign-in and each refresh | Page reload |

---

## 10. Relationships

As built:

```mermaid
erDiagram
  users ||--o{ tutorials : "author_id (string)"
  users ||--o{ progress : "user_id"
  users ||--o{ notifications : "user_id (string)"
  users ||--o{ assets : "uploaded_by (string)"
  users ||--o{ mqtt_brokers : "created_by"
  tracks ||--o{ tutorials : "track_id (category: copy of the name)"
  tutorials ||--o{ versions : "tutorial_id"
  tutorials |o--o| versions : "published_version_id"
  tutorials |o--o| versions : "workflow review and approved pins"
  tutorials ||--o{ progress : "tutorial_id"
  tutorials ||--o{ notifications : "tutorial_id (string)"
  tutorials ||--o{ asset_refs : "tutorial_id (string)"
  assets ||--o{ asset_refs : "asset_id"
  versions }o--o{ assets : "IDs and URLs in props"
  versions }o--o{ mqtt_brokers : "brokerId in props"
  shop_products }o--o{ tutorials : "tutorial_paths = slug"
  shop_products }o--o{ assets : "image_ids"
```

Planned:

```mermaid
erDiagram
  tracks ||--o{ tutorials : "track_id"
  series ||--o{ series_versions : "series_id"
  series |o--o{ tutorials : "tutorials.series_id"
  series ||--o{ series_follows : "series_id"
  series ||--o{ user_badges : "series_id"
  users ||--o{ series_follows : "user_id"
  users ||--o{ user_badges : "user_id"
  users ||--o{ poll_votes : "user_id"
  tutorials ||--o{ poll_votes : "tutorial_id"
  users |o--o{ audit_log : "actor_id"
  tutorials ||--o{ analytics_events : "tutorial_id"
  tutorials }o--o{ shop_products : "published_parts.product_id"
  versions }o--o{ assets : "asset_ids"
```

What happens to each reference when its target goes:

| Reference | Type today | When the target is deleted, today | Decided |
|---|---|---|---|
| `tutorials.author_id` → `users` | string | The tutorials are unchanged; the ID points at the minimal record | Built (D-2) |
| `tutorials.track_id` → `tracks` (and `category`, a copy of the name) | ObjectId, since 0.4.0 | `track_id` is cleared; `category` stays as text. A rename rewrites `category` | Built (C-2) |
| `tutorials.published_version_id`, `workflow.review_version_id`, `workflow.approved_version_id` → `versions` | ObjectId | Can't happen: the version is pinned before anything points at it, and pinned versions are never pruned | Built (D-1) |
| `tutorials.workflow.*_by`, `versions.created_by`, `assets.uploaded_by` → `users` | string | Point at the minimal record | Built (D-2) |
| `versions.tutorial_id` → `tutorials` | ObjectId | Deleted with the tutorial | Deleted with the tutorial (D-5) |
| `progress.user_id`, `progress.tutorial_id` | ObjectId | Deleted with either | Built (D-2, D-5) |
| `notifications.user_id`, `notifications.tutorial_id` | string | Deleted with either | Built (D-2, D-5) |
| `asset_refs` → `assets`, `tutorials` | uuid; string | Deleted with either | Retired (C-6) |
| Page-tree props → `assets` | ID or URL | The purge breaks the block | A file stays in use while any kept version, product or banner uses it (C-6) |
| Page-tree `brokerId` → `mqtt_brokers` | string | The block shows nothing | Unchanged |
| `shop_products.tutorial_paths` → `tutorials.slug` | slug | Dangling | Replaced by `tutorials.published_parts` (D-9) |
| `shop_products.image_ids`, banner `media_url` → `assets` | uuid; URL | Broken image | Count as uses (C-6) |
| `mqtt_brokers.created_by`, `platform_settings.updated_by` → `users` | ObjectId; string | Point at the minimal record | Built (D-2) |

---

## 11. Access rules

What each role can do with each kind of data, as built at `07cb12e`. "Own" means records the person created or that belong to them.

| Data | Anonymous | `viewer` | `author` | `editor` | `admin` |
|---|---|---|---|---|---|
| Published tutorials and their published page trees | Read | Read | Read | Read | Read |
| Tracks, theme, banners, font pairings, search, the shop catalogue, home-page figures | Read | Read | Read | Read | Read |
| Create a tutorial | No | No | Yes | Yes | Yes |
| Tutorial metadata and theme, in any status | No | No | Own: read, edit | All: read, edit | All: read, edit |
| List every tutorial | No | No | No | Yes | Yes |
| The latest (draft) page tree | No | No | Own | Any | Any |
| Take the editing lock; save; restore | No | No | Own | Any | Any |
| Versions: list, read, compare | No | No | Own | All | All |
| Submit for review | No | No | Own | Own | Own; any when the author's account is deleted |
| Approve | No | No | No | Not what they wrote or submitted | The same, unless no other admin is active |
| Request changes, push live | No | No | No | Yes | Yes |
| Publish, unpublish, archive, bring back, delete | No | No | No | No | Yes |
| Tracks: create, edit / delete | No | No | No | Yes / no | Yes / yes |
| Progress, quiz, flashcard and procedure results | In the browser only | Own | Own | Own | Own |
| Votes in polls | Totals, if the poll shows them to everyone | Own; totals as the poll allows | Same | Same | Same |
| Analytics across learners | No | No | No | Read | Read |
| Notifications | No | Own | Own | Own | Own; all of them through a deprecated route |
| The audit log | No | No | No | No | Read |
| Who holds an editing lock | No | Read | Read | Read | Read; list all; force release |
| Users | No | Own (`/me`, builder preferences) | Own | Own | All: read, create, invite, edit, delete |
| Asset metadata: list, read, serve with sign-in | No | Own | Own | All | All |
| Upload a file | No | No | Up to 20 GB | Up to 20 GB | Yes |
| Rename a file; alt text; tags | No | Own | Own | All | All |
| Move to the trash | No | No | Own uploads that are not in use | Yes | Yes |
| Retry a video | No | No | No | Yes | Yes |
| Restore; delete for good; usage; the trash list | No | No | No | No | Yes |
| Files at `/media/{id}` | Any file not in the trash, published or not (D-13) | Same | Same | Same | Same |
| Brokers | No | List, without passwords | List | List | Create, edit, delete, test |
| Live MQTT values (`/ws/mqtt`) | Every topic of every broker | Same | Same | Same | Same |
| MQTT admin views (topics, the message tail, connection state) | No | No | No | No | Read |
| Platform settings, in full | No | No | No | No | Read, edit |
| Shop products | Read | Read | Read | Read | Create, edit, delete |
| E-mail logs | Not reachable through any API: database only | | | | |

Notes:
- **Never sent to a browser:** `hashed_password`, `invite_token_hash`, `password_encrypted` and, when built, `mfa`.
- **Sent to anyone, although nobody needs it:** quiz answers (`options[].correct`), which are in the published page tree (DATA-17). Since `07cb12e` the public by-slug route leaves out `search_text` and `workflow`.
- **Planned rules:**
  - Series follow the tutorial rules.
  - A user can delete their own account after entering their password again (PRD ACC-7).

---

## 12. Status models

### 12.1 Tutorial

```mermaid
stateDiagram-v2
  [*] --> draft : create (author, editor, admin)
  draft --> in_review : submit (its author; an admin if the author is gone)
  in_review --> draft : request changes (editor, admin) or take back (its author)
  approved --> draft : request changes (editor, admin)
  in_review --> approved : approve (editor, admin)
  approved --> published : publish (admin)
  published --> published : push live (editor, admin)
  published --> draft : unpublish (admin)
  draft --> archived : archive (admin)
  in_review --> archived : archive
  approved --> archived : archive
  published --> archived : archive
  archived --> draft : bring back (admin)
  archived --> [*] : delete (admin; decided, archived only)
```

| Transition | Fields written (since `07cb12e`) | Still planned |
|---|---|---|
| submit (the tutorial's author; an admin once the author's account is deleted) | `status`, `updated_at`, `workflow.submitted_at`, `submitted_by`, and the review pin (`review_version_id`, `review_version_number`: the latest save). Removes the approved pin. Refused when nothing has been saved | `pinned_by: review` on the version (D-1) |
| take back (`withdraw`; the tutorial's author) | `status`, `updated_at`, `workflow.withdrawn_at`. Removes the review pin. | — |
| request changes (under review or approved) | `status`, `updated_at`, `workflow.changes_requested_at`, `changes_requested_by`. Removes the review and approved pins | Notify the author (PRD NTF-4) |
| approve | `status`, `updated_at`, `workflow.approved_at`, `approved_by`, `approved_own`, and the approved pin, copied from the review pin. Refused without a review pin | `pinned_by: approved` |
| publish | `status`, `updated_at`, `published_version_id` = the approved pin, `published_at`, `workflow.published_by`. Refused without an approved version | `pinned_by: published`; `published_parts` |
| push live | `published_version_id` = the version named in the request, which must belong to the tutorial; `updated_at`, `workflow.pushed_live_at`, `pushed_live_by` | `pinned_by: published`; `published_parts` |
| unpublish | `status`, `updated_at`. Removes the review and approved pins; keeps `published_version_id` and `published_at` | |
| archive | `status`, `updated_at`, `workflow.archived_at`, `archived_by` | |
| bring back (`unarchive`) | `status`, `updated_at`, `workflow.unarchived_at`, `unarchived_by`. Removes the review and approved pins. A series claims its tutorials again, but for those now in another series | |
| every transition | Applied only if the status is still the one read: of two transitions at the same moment, one gets 409 | An `audit_log` entry (D-3) |

Saving is allowed in every status and never moves a pin.

An archived tutorial keeps its `published_version_id`. Readers can't reach it, because every public query asks for `status: "published"`.

### 12.2 Asset processing and the trash

```mermaid
stateDiagram-v2
  [*] --> n_a : image or PDF uploaded
  [*] --> pending : video uploaded
  pending --> pending : queued again after 15 minutes, if the queue is empty
  pending --> processing : the worker starts
  processing --> ready : FFmpeg succeeds
  processing --> failed : FFmpeg fails, 6 hours pass, or 3 retries are used up
  processing --> pending : 30 minutes without a sign of life
  failed --> pending : retry (editor, admin)
```

```mermaid
stateDiagram-v2
  [*] --> live
  live --> trashed : move to the trash (uploader, editor, admin)
  trashed --> live : restore (admin)
  trashed --> [*] : delete for good (admin), or nightly after 7 days
```

### 12.3 Account

| State | Fields | Can sign in |
|---|---|---|
| Active | `is_active: true` | Yes |
| Invited | `is_active: false`, `invite_status: "pending"`, `hashed_password: ""`, `invite_token_hash`, `invite_expires_at` | No. The person opens the link in the invitation (it works once, for 7 days) and sets a password; the account becomes active and they are signed in. Inviting the address again sends a new link and voids the old one |
| Deactivated | `is_active: false` | No |
| Deleted | `is_active: false`, `deleted_at`: only the minimal record is left (section 13.3) | No |

### 12.4 Others

- **E-mail log:** `pending` → `sent` or `error`.
- **Broker connection** (Redis, `mqtt:bridge:{id}:state`): `connected`, `reconnecting`, `disconnected`, `invalid_url`, `refused_address`, `idle`. The leader refreshes `connected` every 10 s while the connection is open, whether or not messages arrive; a missing key is reported as `disconnected`.
- **Series** (#83): the same states and transitions as tutorials, except that the series' own author submits it, and takes it back, whatever their role. Once the author's account is deleted, an admin does.

---

## 13. Data rules

### 13.1 Retention

Decided on 2026-12-15 (D-1, D-4):

| Data | Kept | How |
|---|---|---|
| `versions`, `series_versions` | Pinned versions for ever; the 50 newest unpinned versions per tutorial or series | A nightly job (section 13.2) |
| `progress`, `poll_votes`, `series_follows`, `user_badges` | While the account exists. Progress and votes also go when their tutorial is deleted | Deleted with the account (13.3) or the tutorial (13.4) |
| `sessions` | 30 days from the sign-in | TTL index on `expires_at` |
| `notifications` | 12 months | TTL index on `created_at`, 31,536,000 s |
| `email_logs` | 90 days; type, recipient and status only | TTL index on `created_at`, 7,776,000 s. `payload` isn't stored since `07cb12e` |
| `event_outbox` | Until Kafka takes the event; nothing expires an entry | Deleted once sent |
| `handled_events` | 14 days | TTL index on `handled_at`, 1,209,600 s |
| `event_dead_letters` | For ever today. Recommended: 30 days (DATA-22) | Planned: TTL index on `failed_at`, 2,592,000 s |
| `audit_log` | 2 years | TTL index on `at`, 63,072,000 s (created by tutorial-svc) |
| `analytics_events` | 2 years | TTL index on `timestamp` (already exists) |
| Assets in the trash | 7 days | Nightly purge (section 8.4) |
| A deleted account's minimal record | For ever | Section 13.3 |
| Kafka topics | `email.otp` 1 hour; `email.account_notice` and `email.user_invited` 1 day; other topics 7 days (the broker's default) | Set by the producers at startup (`ENSURE_TOPICS`) |
| Redis | Each key's expiry (section 7). The durable instance's append-only file keeps keys on disk until Redis rewrites it | |
| Browser storage | Until the browser or the person clears it. Reading progress is cleared once it is copied to an account (D-12). A builder session is deleted when its page is saved. Recommended: also clear progress at sign-out (DATA-19) | |
| Container logs | 5 × 10 MB per container | Docker log rotation |
| Backups | Today: the newest 7 nightly copies of MongoDB and the files (not Redis), on the server (`scripts/backup/`). Planned off-server copies (TRD AVL-2): 7 daily, 4 weekly, 6 monthly | Erased data stays in backups for 7 days today, and up to 6 months once off-server copies exist; the Privacy Policy must say so |

### 13.2 Version retention

Decided (D-1).

**Pins.** A version gets a reason in `pinned_by` when the reason first applies, and never loses it:

| Pin | When |
|---|---|
| `label` | Saved with a label, including restores, which are labelled `Restored from v{n}` |
| `review` | Submitted for review |
| `approved` | Approved |
| `published` | Became `published_version_id`, through publish or push live |

The workflow sets the pin before it points at the version, and refuses (409) if the version is gone.

**Pruning.**
- Every night at 04:00 UTC, after the backup, for each tutorial and each series: keep the 50 newest versions without a pin, and delete the other unpinned versions, for good.
- The latest version is the working draft, and it is always kept: it is pinned or among the 50 newest.
- tutorial-svc does it (`utils/retention.py`), in one worker: whoever moves the date on in `scheduled_jobs` (section 5.25) has the night. A run that fails is not repeated; the next night does its work.
- A delete names its conditions again, so a version pinned a moment before stays.
- Only versions with `pins_tracked` can go: those saved since this was built, and older ones once the migration below has worked out their pins.

**Effects.**
- A file used only by pruned versions stops counting as in use (C-6).
- Storage per tutorial is at most (pinned versions + 50) × the tree's size.

**Migration** (`scripts/migrations/0004-version-pins.py`).
- Without it, no version saved before this was built is ever deleted. Without `--apply` it changes nothing and says, per tutorial and series, how many versions the next night would delete.
- Versions with a label get `label`. What each tutorial and series points at now gets `review`, `approved` and `published`, and so does every version the audit log (section 5.18) has a step for.
- A version that was reviewed or published before the audit log existed, and replaced since, can't be told from any other save. It goes if it has no label and isn't among the 50 newest.
- Tutorials that were in review or approved before `07cb12e` have no pins, so approve and publish refuse them until the author submits again ([ADR-0009](adr/0009-publish-the-reviewed-version.md)).

### 13.3 Deleting an account

Decided (D-2): personal data is erased, and content stays.

**Who can delete.** An admin (PRD ADM-1), or the person themself after entering their password again (ACC-7, planned).

| Data | Action |
|---|---|
| `users` | Keep `_id`, `full_name` and `created_at`. Set `deleted_at` and `is_active: false`. Remove everything else: `email`, `username`, `hashed_password`, `role`, `last_login`, `age_confirmed_at`, `invite_status`, `editor_prefs`, `preferences` and `mfa` among them. For one release more, because the previous one needs them, `username` and `email` hold made-up values (`deleted-<id>`, `deleted-<id>@deleted.invalid`) and `role` holds `viewer`; the partial unique indexes (C-4) then let them go |
| `progress`, `notifications`, `poll_votes`, `series_follows`, `user_badges` | Delete the person's documents |
| `sessions` | Delete the person's documents, which ends the sessions |
| `email_logs` | Delete the documents sent to the address |
| `event_outbox`, `event_dead_letters` | Delete the queued events that hold the person's address, and the failed ones that hold their address or ID. `user.deleted` itself stays until it is sent or, if it failed, until it expires: it tells whose data is still to be removed |
| `analytics_events` | Remove `user_id`; the events stay, unlinked. Nothing writes the collection yet, so nothing does this yet |
| `audit_log` | Kept; `actor_id` points at the minimal record |
| `tutorials`, `versions`, `series`, `assets` | Unchanged. Bylines show the name kept on the minimal record (PRD PLT-7) |
| Redis | Release any editing lock the person holds. The counters of failed sign-ins expire by themselves, within hours (section 7) |
| Backups | The data stays until the backups rotate: 7 days today, up to 6 months once off-server copies exist |

**How.**
1. user-svc closes the account: `is_active: false`, `deleted_at` and `deletion`. Nobody can sign in to it from here on.
2. It writes the `audit_log` entry, publishes `user.deleted`, which carries the ID and the address, and deletes the sessions.
3. It replaces the account with the minimal record.
4. Each owner removes its own data when it receives the event:
   - tutorial-svc: progress, notifications and locks; votes, follows and badges once they exist;
   - notif-svc: e-mail logs, and queued and failed events.

Every step is safe to repeat: Kafka delivers events at least once, and a deletion can be interrupted. One that is, is finished when user-svc starts again, or when an admin deletes the person again; the person stays in the list of people until then (`services/user-svc/utils/erasure.py`).

**Built**, but for the made-up address and user name, and what doesn't exist yet (follows, badges, analytics events). Also:
- Accounts deleted before this was built left no record, so what they wrote has no byline.
- The address is free again at once: the person can sign up or be invited anew, as someone new.
- An e-mail to the account that was still waiting when the account went is not sent, and leaves no record.
- An access token lasts up to 15 minutes after the account is gone. Progress saved with one is taken back, and the save answers `401`.
- A deleted author's tutorial or series can still go through review: an admin submits it in the author's place.

### 13.4 Deleting a tutorial

Decided (D-5) and built: only an admin can delete a tutorial, and only an archived one. Any other status answers `409`.

tutorial-svc removes:
- the tutorial;
- its `versions`;
- learners' `progress` for it;
- `notifications` about it;
- its `asset_refs`, while that collection exists (C-6);
- its `poll_votes`;
- its editing lock;
- `tutorials.series_id` (it goes with the document). The series' saved snapshots keep the old `tutorial_id`, and the series editor shows it as removed until the author saves a new version.

Then:
- tutorial-svc writes an `audit_log` entry. It publishes no event, because nothing needs one: search-svc finds only published tutorials, which can't be deleted.
- `analytics_events` stay until they expire, so site totals stay right.
- The slug can be used again.

What belongs to the tutorial goes first, and the tutorial last. A delete that stops part way leaves it there, archived, and deleting it again finishes the work.

A **series** follows the same rule: archived only, its `series_versions` go with it, and its tutorials stay, out of any series.

### 13.5 Files

- A file is deleted only when no asset document, live or in the trash, still holds its path (C-6, DATA-1).
- A file stays in use while any kept version, product or banner refers to it; moving it to the trash is refused unless forced.
- Deleting an asset for good, by hand or in the nightly purge, writes an `audit_log` entry.

### 13.6 Startup and seeding

Startup code runs in every uvicorn worker, so it must be safe when two workers race:
- **`platform_settings`:** inserted with a fixed `_id`; the worker that loses the race ignores the duplicate-key error.
- **`font_pairings` and `shop_products`:** `insert_many(ordered=False)` into an empty collection; only duplicate-key errors (11000) are ignored. A collection that holds anything is left alone, also when an earlier seeding stopped part-way: a missing entry can't be told from one an admin deleted.
- **`tracks`:** as `font_pairings`, into an empty collection only, so a default track that an admin deleted stays away.
- **Indexes:** `create_index` is idempotent. A unique index can't be made while two documents hold the same value: the service then doesn't start, and logs which value it is, until someone removes one of them.
- **Validators** (D-8): `create` or `collMod`, only when a collection's schema isn't the one of this release. A failure is logged and doesn't stop the service.

### 13.7 Migrations

**Process** (default C-14):
- Each data migration is a script in `scripts/migrations/NNNN-short-name.py`.
- Scripts are idempotent and run by hand, before or after a deploy as the script says.
- Each script records itself in a `schema_migrations` collection (`_id`: the script's name; `applied_at`).
- Changes stay additive, so the previous release still runs (TRD AVL-4).
- Take a backup first, once backups exist.

**Planned migrations, in a workable order:**
1. Fix DATA-1 before anything else; no data change is needed. Done (PR #22).
2. Convert references stored as text to ObjectId (C-1): `scripts/migrations/0006-author-references.py` for those that release 0.14.0 reads either way. The others follow one release later (section 3.2).
3. Lower-case e-mail addresses (C-3): `scripts/migrations/0007-email-addresses.py`. It changes nothing while two accounts differ only in capitals.
4. `student` → `viewer` (PRD ACC-9): `scripts/migrations/0010-reader-role.py`, after the deploy. Again after a rollback, because the older release gives `student` to whoever signs up.
5. Fill `tutorials.track_id` from `category` by matching track names (C-2): `scripts/migrations/0001-tutorial-track-id.py`, written for 0.4.0.
6. Fill `pinned_by` in `versions` and `series_versions` (D-1): `scripts/migrations/0004-version-pins.py`, first without `--apply` (section 13.2). It can be run again at any time.
7. Fill `versions.asset_ids` (C-6). Then retire `asset_refs` and `storage_files`.
8. `email_logs`: remove `payload` from documents written before `07cb12e`: `scripts/migrations/0005-email-log-payload.py`. The TTL indexes for `email_logs`, `notifications` and `event_dead_letters` (D-4, DATA-22) are created at start-up.
9. Remove the indexes that others replace, the plain unique ones on `users` among them (C-4, C-5): `scripts/migrations/0008-surplus-indexes.py`, after every service has started in the new release. Remove the fields nothing uses (DATA-16): `scripts/migrations/0009-leftover-fields.py`. Both again after a rollback. The validators (D-8) need no migration, only `mongo/init/10-service-users.js` once more on an existing database (section 3.5).
10. Page tree 1.9 (C-9), with the DATA-10 fixes, in the release after the one that stores votes (section 6.6).
11. Shop prices: set `price_minor` to `price` × 100, rounded, and set `platform_settings.store_currency`. Keep `price` until no running release reads it (D-11).
12. Argon2id needs no batch run: each hash is replaced at the next sign-in (TRD SEC-2).
13. Remove the versions, progress, votes, notifications and `asset_refs` of tutorials deleted while a deletion still left them behind: `scripts/migrations/0002-tutorial-orphans.py`. It can be run again at any time, and should be whenever tutorial-svc logs `tutorial_cleanup_failed`.
14. Make the web copies of photos uploaded before 0.13.0 again, the way the photo was taken: `scripts/migrations/0003-photo-rotation.py`, after deploying 0.13.0. It can be run again at any time.
15. Take the camera's notes out of the videos converted earlier, and queue those that failed or that some browsers can't play: `scripts/migrations/0011-converted-videos.py`, after the deploy. It can be run again at any time.

### 13.8 Change history

How the built schema differs from EngSpec §13:

| Area | EngSpec v2 | As built |
|---|---|---|
| `users` | Fixed fields | Adds `editor_prefs` and `invite_status` |
| `tutorials` | `author_id` an ObjectId; `current_version_id` kept current; `metadata.og_image_asset_id`; full `workflow` with review notes | no `current_version_id`; no OG image; `workflow` keeps only the latest event of each kind, plus the version pins; adds `theme` |
| `versions` | `autosave` (20 kept), `manual`, `published` | Every builder save is `manual`; the cap of 50 autosaves never applies; `published` is never written |
| `assets` | ObjectId `_id`; `width`, `height`; type `other` | UUID `_id`; `image_width`, `image_height`; no `other`; adds de-duplication, the trash, focal point, `purpose`, transcoding progress |
| Files | Served by nginx at `/assets/` and `/videos/` | Served by asset-svc at `/media/{id}` |
| Locks | 30-minute expiry; force release audited | 10-minute expiry; no audit |
| New collections | None | `tracks`, `notifications`, `asset_refs`, `storage_files`, `font_pairings`, `shop_products`, `email_logs`, `event_outbox`, `event_dead_letters`, `sessions` |
| `platform_settings` | ObjectId `_id` | `_id: "platform"`; adds `banners` |
| `progress` | Quiz results | Adds flashcard and procedure results |
| `analytics_events` | Written by the API | Indexes only |

| Date | Change |
|---|---|
| Before 2026-12-15 | Page-tree schema 1.0 to 1.8 (section 6.6) |
| 2026-12-15 | This document; ten decisions of the product owner (section 16) |
| 2026-12-16 | The open questions answered: decisions D-11 to D-13 (section 16) |
| 2026-12-16 | `07cb12e` (PR #16): `event_outbox` and `event_dead_letters`; invitation fields on `users`; the workflow's version pins and actor fields on `tutorials`; `email_logs` without `payload`; two Redis instances; one MongoDB user per service; `html_embed` loses its `sandbox` prop. This document updated to match |
| 2026-12-21 | `sessions` ([ADR-0030](adr/0030-session-records-and-short-access-tokens.md)); the refresh-token blocklist in Redis removed |

---

## 14. Size and growth

Estimates. They use the year-one targets (PRD M-1: 50 published tutorials; M-5: 500 learner accounts; M-4: 1,000 readers a month) and TRD CAP-2 and CAP-3 for scale. Sizes are before MongoDB's compression.

| Data | Unit | Year one | At 10,000 tutorials | Grows with |
|---|---|---|---|---|
| `users` | About 1 KB | About 550 documents, under 1 MB | Tens of MB | Sign-ups |
| `sessions` | About 0.5 KB | A few hundred at a time | The sign-ins of 30 days | Sign-ins |
| `tutorials` | 2–5 KB, plus up to about 50 KB of `search_text` | About 80 documents, under 5 MB | Up to about 0.5 GB | Tutorials |
| `versions` | 20–100 KB a tree | Up to 60 trees per tutorial under D-1, so up to about 0.5 GB | About 20–60 GB | Saves, capped by D-1 |
| `progress` | About 1 KB | About 2,500 documents, 3 MB | Learners × tutorials started | Learners |
| `notifications` | About 0.3 KB | A few thousand | Capped at 12 months | Workflow events × editors and admins |
| `assets` (metadata) | About 1 KB | Hundreds to a few thousand | Tens of MB | Uploads |
| Files | | About 10 GB of video and 100 MB of images (TRD CAP-3) | About 2 TB, mostly video (EngSpec §15.3) | Video uploads |
| `analytics_events` | About 0.3 KB | 100,000–500,000 a month; at most about 3.5 GB at the 2-year cap | Grows with readers, not tutorials | Readers |
| `email_logs` | About 0.3 KB | Hundreds at a time (90-day cap) | Same | Sign-ups and resets |
| `event_outbox`, `event_dead_letters` | About 1 KB | Empty while Kafka and the consumers are healthy | Same | Kafka outages; failing handlers |
| `audit_log` | About 0.5 KB | Under 10,000 a year | Same | Admin and workflow activity |
| Redis | | Under 10 MB in use | Grows with live topics and caches | |
| IndexedDB, per author | Up to about 10 MB per tutorial open in the builder | | | Undo history |

---

## 15. Findings

Found while writing this document by reading the code at `791b6b7`, then checked again at `07cb12e`, which fixed some of them. DATA-22 is new in `07cb12e`. Severity uses the TAD's scale:

| Severity | Meaning |
|---|---|
| **High** | Can expose data, let someone act beyond their role, lose data, or break a Must requirement in production now |
| **Medium** | Will cause failures or exposure under foreseeable conditions, or slows every change |
| **Low** | Clean-up, or a small effect |

The findings are kept in the owner's internal documents, not in this repository.

---

## 16. Decisions and questions

### 16.1 Decided by the product owner

D-1 to D-10 were decided on 2026-12-15. D-11 to D-13 were decided on 2026-12-16, answering the questions this document had left open.

| ID | Question | Decision | Section |
|---|---|---|---|
| D-1 | How long are saved versions kept? | Versions with a label, and any version that was ever under review, approved or published, are kept for ever. Of the others, the 50 newest per tutorial are kept, and older ones are deleted nightly | 5.5, 13.2 |
| D-2 | What does deleting an account do? | Personal data is erased. A minimal record (ID, display name, deletion date) keeps bylines and history. Tutorials and uploads stay as they are, instead of the person's tutorials being archived | 13.3 |
| D-3 | What does the audit log record? | Every workflow transition, plus admin actions: role changes, activation and deactivation, invitations, deletions, settings and theme changes, broker changes, force-released locks and files deleted for good | 5.18 |
| D-4 | How long is operational and personal data kept? | E-mail logs 90 days (type, recipient and status only); notifications 12 months; audit log 2 years; analytics events 2 years; progress while the account exists; the trash 7 days | 13.1 |
| D-5 | What does deleting a tutorial do? | Only archived tutorials can be deleted. Deleting one also removes its versions, progress, notifications and asset references, and the audit log records it | 13.4 |
| D-6 | How are series stored, and by which service? | A `series` collection and `series_versions` snapshots, with the same workflow and pinned-version publishing as tutorials, in tutorial-svc. This closes TAD TQ-5 | 5.20 |
| D-7 | Can a learner change their poll vote? | No: the first vote is final | 5.19 |
| D-8 | Should MongoDB check document shapes? | Yes: `$jsonSchema` validators written from this document, at level `moderate`. They warn for one release, then reject | 3.5 |
| D-9 | Where does a tutorial's parts list live? | A `parts_list` block in the page tree, reviewed and versioned with the content. The shop's "used in" links are worked out from published page trees | 5.4, 6.3 |
| D-10 | How are anonymous readers counted? | A random visitor ID kept in localStorage, never linked to an IP address, and disclosed in the Privacy Policy. **Refined 2026-12-16** by Security SD-13: the ID is stored only after the reader consents; without consent, visits are counted instead of readers | 5.17, 9 |
| D-11 | How are prices stored? (was DQ-1) | As a whole number of minor units (cents) in `price_minor`, in one store currency set in platform settings (`store_currency`, an ISO 4217 code). Orders will copy the currency. The payment provider and taxes (PRD Q-3) are still open | 5.12, 5.15, 13.7 |
| D-12 | Is reading progress kept on the device copied to an account? (was DQ-2) | Yes. A new account takes it automatically. Signing in to an existing account asks first, because on a shared computer the progress may be someone else's. The higher percentage wins, and the device copy is then cleared | 5.7, 9 |
| D-13 | Do files used only by unpublished tutorials stay reachable by link? (was DQ-3) | Yes: `/media/{id}` stays public, because the IDs can't be guessed. To be recorded in the Security model, and revisited if private or paid content is added | 8.2, 11 |

### 16.2 Defaults chosen while writing

These follow from the code, the decisions above or common practice. Any of them can be changed.

| ID | Default | Why | Section |
|---|---|---|---|
| C-1 | A reference has the same BSON type as the `_id` it points to | Ends silent misses (DATA-3, DATA-4) | 3.2 |
| C-2 | `tutorials.track_id` links a tutorial to its track; `category` stays as a copy of the name. Deleting a track clears it on its tutorials. Built in 0.4.0 | Renaming a track stops breaking links (DATA-5) | 5.4 |
| C-3 | E-mail addresses are lower-cased on write, and lookups ignore case. Built (P2-13) | DATA-13 | 5.3 |
| C-4 | The unique indexes on `users.email` and `users.username` are partial. Built (P2-13) | Many deleted accounts' records can exist without either field (D-2) | 5.3 |
| C-5 | Each owner service creates its own indexes (built, P2-13) and validators (built, P2-14); `scripts/create-indexes.js` is deleted | One place per collection ([ADR-0003](adr/0003-one-shared-mongodb-database.md)) | 3.5 |
| C-6 | A file's uses are worked out from `versions.asset_ids`, `shop_products.image_ids` and banner `media_url`s. `asset_refs` and `storage_files` are retired. A file is deleted only when no asset document holds it | DATA-1, DATA-3; uses stay correct without bookkeeping in the browser | 5.5, 8.3, 13.5 |
| C-7 | `audit_log` is written directly by the service that acts (inserts only) and owned by tutorial-svc. It also covers tracks, font pairings and shop products | An audit entry must exist exactly when the action happened; events can arrive twice or end up as dead letters | 5.18 |
| C-8 | Admins' and editors' authenticator secrets are encrypted with their own key, held only by auth-svc. Recovery codes are stored as Argon2id hashes | A leaked `FERNET_KEY` shouldn't also expose second factors. Since `07cb12e` each container gets only its own variables, so only auth-svc would hold the key | 5.3 |
| C-9 | Poll options get stable IDs and `results_visibility` within page-tree schema 1.8; 1.9 only tidies the form | Votes must survive edits to a poll (D-7); PRD LRN-6 | 6.6 |
| C-10 | Series membership is `tutorials.series_id`. Series saves use an optimistic check, not a lock | Enforces one series per tutorial (SER-7); series pages are small forms | 5.20 |
| C-11 | `tutorials.published_parts` is worked out by tutorial-svc from the published version | The shop and series pages read parts without opening page trees (D-9) | 5.4 |
| C-12 | `analytics_events` stores no IP address or user-agent string | The least personal data that meets M-4 (D-10) | 5.17 |
| C-13 | New page-tree props are snake_case | Matches the database and most recent blocks | 3.4 |
| C-14 | Data migrations are idempotent scripts in `scripts/migrations/`, run by hand and recorded in `schema_migrations` | A release with a data script is deployed by hand ([ADR-0032](adr/0032-deploy-on-merge-pulled-by-the-server.md)); a script must never run twice by accident | 13.7 |

### 16.3 Open

None of this document's own questions are open: DQ-1 to DQ-3 became D-11 to D-13. Two questions in other documents still affect it:
- TAD question TQ-6 (how analytics events reach analytics-svc) affects section 5.17.
- PRD question Q-3 (the store's payment provider and taxes) affects the store's carts and orders, which aren't designed yet (section 5.15).

---

## 17. Traceability

| Requirement | Section |
|---|---|
| PRD ACC-1 to ACC-5, ACC-8 | 5.3, 7, 12.3 |
| PRD ACC-7, PLT-5 | 13.3 |
| PRD ACC-9; TRD SEC-2, SEC-9 | 5.3, 13.7 |
| PRD READ-4 | 5.4, 6.3 |
| PRD LRN-1 to LRN-4, LRN-7 | 5.7, 9 |
| PRD LRN-6 | 5.19, 6.6 |
| PRD BLD-7, BLD-8 | 5.5, 9, 13.2 |
| PRD BLD-9, ADM-5 | 7, 11 |
| PRD BLD-12 | 5.4 |
| PRD BLK-1, BLK-2 | 6.3, 6.5 |
| PRD MED-1 to MED-6 | 5.9, 8 |
| PRD PUB-1 to PUB-7; metric M-2 | 5.18, 12.1 |
| PRD NTF-1 to NTF-6 | 5.8 |
| PRD LIVE-1 to LIVE-5; TRD SEC-5 | 5.14, 7 |
| PRD SHOP-1 to SHOP-4; SHOP-3, SER-14 | 5.15, 5.4, 6.3 |
| PRD SHOP-6, Q-3 | 5.12, 5.15 |
| PRD SER-1 to SER-13 | 5.20, 5.21 |
| PRD ADM-1 to ADM-6; metric M-4 | 5.3, 5.12, 5.17 |
| PRD PLT-7 | 13.3 |
| TRD AVL-2, AVL-4 | 4, 13.1, 13.7 |
| TRD CAP-2, CAP-3 | 14 |
| TRD SEC-1, SEC-3 | 7, DATA-2 |
| [ADR-0003](adr/0003-one-shared-mongodb-database.md) | 3.5, 5.2 |
| [ADR-0009](adr/0009-publish-the-reviewed-version.md) | 5.4, 12.1, 13.2 |
| [ADR-0015](adr/0015-pluggable-file-storage.md) | 8.1 |
| [ADR-0027](adr/0027-separate-durable-and-cache-redis.md) | 7 |
