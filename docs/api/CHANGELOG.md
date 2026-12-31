# Changelog: TechLearn API and Event Contract

Every change to the contract in this folder: the HTTP API (`*.openapi.yaml`) and the events (`events.asyncapi.yaml`). One version covers all files. Versions follow semantic versioning, and the change policy is in [README.md](README.md), section 10. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

Each entry says what changed for a client, and what a client must do about it.

## [Unreleased]

### Added

- `brand_primary_dark` in the theme (`PUT /api/v1/settings`, `GET /api/v1/settings`, `GET /api/v1/settings/theme`): the brand colour of dark mode, only when an admin chose one. A client that doesn't know it needs no change. Sending `brand_primary` without it removes the stored one.
- `GET /api/v1/audit-log` (admins): who did what, and when, paged like every list, with the filters `action`, `target_type`, `target_id` and `actor_id`. Every workflow step of a tutorial or series, and admins' changes to accounts, settings, tracks, products, brokers, locks and files.
- `GET /api/v1/tutorials/{tutorial_id}/polls/{block_id}`: a published poll's results, if its author shows them to the caller, and the caller's own vote. `POST …/votes` with `{"option_ids": [...]}` votes, once: a second vote answers `409`.
- `PUT /api/v1/progress/{tutorial_id}/flashcards/{block_id}/progress` with `{"known": [...], "learning": [...]}` replaces what is stored about a deck, for starting it over.
- `POST /api/v1/tutorials/{tutorial_id}/unarchive` and `POST /api/v1/series/{series_id}/unarchive`: an admin brings an archived tutorial or series back as a draft. `allowed_actions` of an archived one names it.
- `POST /api/v1/tutorials/{tutorial_id}/withdraw` and `POST /api/v1/series/{series_id}/withdraw`: the author takes back what they submitted, until it is approved. `allowed_actions` can name `withdraw`.
- `force` in `POST /api/v1/assets/bulk-delete`.
- `X-Page-Version` on `GET /api/v1/tutorials/{tutorial_id}/page-tree`, and `_base_version_id` in the `PUT`: send the one back as the other, and a save over a version you haven't seen answers `409` (`edited-meanwhile`) and saves nothing. Without it nothing changes.

### Changed

- `q` in `GET /api/v1/assets` finds parts of words, also in a file's alternative text and tags; each word must be found. `sort=name` no longer puts capitals first.
- The first message on `/ws/mqtt`, the cached value (`cached: true`), has the time the value came in `ts`, which was always `null`.
- `PUT /api/v1/settings` answers `422` for a theme that can't be read or isn't offered: a `brand_primary` that isn't `#rrggbb` or has less than 4.5:1 contrast with white and with the page, a `border_radius` other than `0px`, `3px`, `6px`, `10px`, `16px` or `24px`, or a `font_family` that isn't one of the five offered. What is stored already is still served.
- The theme's `brand_secondary`, `brand_accent`, `background`, `surface`, `text_primary`, `text_secondary`, `hero_bg` and `code_theme` are still accepted, stored and served, but the site no longer uses them.
- `DELETE /api/v1/tutorials/{id}` and `DELETE /api/v1/series/{id}` delete only what is archived. Any other status answers `409` with type `invalid-transition`: archive it first (`POST …/archive`). (D-5)
- `DELETE /api/v1/users/{id}` keeps the person's name for the bylines of what they wrote. To a client the account is gone, as before: it isn't listed, and reading it answers `404`. (D-2)
- E-mail addresses ignore capitals: signing in, signing up, resetting a password and inviting take `Ann@Example.org` and `ann@example.org` for one address. Accounts answer with it in small letters.
- There is one reader role, `viewer`: signing up gives it, and accounts that were `student` answer with it. `student` is still accepted wherever a role is sent, and means `viewer`. A client that looks for `student` should look for `viewer`.
- `PUT` and `POST` under `/api/v1/progress/{tutorial_id}` take progress in published tutorials only, and answer `404` for any other. A quiz score above `max_score`, and an ID longer than 128 characters, answer `422`.
- The size limit for a video that an admin saves (`video_max_upload_mb` in `PUT /api/v1/settings`) counts at once for `POST /api/v1/assets`: a larger video answers `413`. It can be at most 590, what the site lets through in one request; more answers `422`.
- `public_url` of a file is worked out for each answer, so it follows a change of CDN.
- `POST /api/v1/assets/bulk-delete` answers `409` (`file-in-use`) and moves nothing when one of the files is in use, with `asset_ids`, `tutorials` and `places`. Send `force: true` to move them all the same.
- `POST /api/v1/tutorials/{tutorial_id}/submit` accepts an editor or an admin for a tutorial they wrote.
- `POST /api/v1/tutorials/{tutorial_id}/approve` and `POST /api/v1/series/{series_id}/approve` answer `403` to the author and to whoever submitted it. The exception is an admin when no other admin is active.
- `POST /api/v1/assets/{asset_id}/retry-transcode` works for the uploader too, not only for editors and admins.
- `POST …/request-changes`, for tutorials and series, also works on an approved one.
- `tutorial_count` in `GET /api/v1/series/published` leaves out tutorials that were archived or deleted.
- `POST /api/v1/series/{series_id}/submit` answers `409` when one of the tutorials is in another series.
- A request with a body over 64 KB answers `401` without a valid access token, before the body is checked (a `422` until now).
- `GET /api/v1/tutorials/by-slug/{slug}/page-tree` leaves out blocks with `visible: false`, and blocks of a tab or accordion item that was removed.
- `GET /api/v1/assets/{asset_id}/serve` sends `Cache-Control: private` instead of `public`, and `no-store` without an `ETag` for a video that isn't converted yet.
- `POST /api/v1/assets` answers `413` for a picture over 20 MB and a PDF over 50 MB, with `max_bytes`; an upload over 600 MB is refused before it is read (it was 2 GB).
- `POST /api/v1/assets/{asset_id}/ref` answers `404` when the file or the tutorial doesn't exist, `403` to someone who may not edit the tutorial, and `422` for a `block_id`, `tutorial_id` or `field` over 64 characters.
- `POST /api/v1/tutorials/{tutorial_id}/versions/{version_id}/restore` counts with page saves: 60 a minute per client IP.

### Removed

- Fields that never held anything of use: `embed_url` of files, `diff_summary` of versions (a restored version's `label` says it), and `bridge_enabled` of brokers. Sending `bridge_enabled` is still allowed and does nothing.

### Deprecated

- `GET /api/v1/notifications/admin/audit`. Use `GET /api/v1/audit-log`: it says who acted, and has every step.

### 1.0.0 (planned)

The contract as it is in 0.12.0, published at `/developers/api/`, after which the public-API policy applies (decisions A-4 and A-5).

## [0.12.0] - 2026-12-28

Ships with TechLearn 0.15.1. A client of 0.11.0 notices it only if it sends more than the new limits.

### Changed

- A request's body may be at most 1 MB, and the page tree in `PUT /api/v1/tutorials/{tutorial_id}/page-tree` 2 MB (it was 16 MB). A larger one is answered with `413` and the type `payload-too-large`. Uploads (`POST /api/v1/assets`) keep their limits.

## [0.11.0] - 2026-12-26

Ships with TechLearn 0.15.0. Nothing here breaks a client of 0.10.0. The reference is public from this version on, at `/developers/api/`.

### Added

- `tutorial` in each record of `GET /api/v1/progress`: the slug, title, track (`category`) and difficulty of a published tutorial, `null` for any other. A learner can't read a tutorial by its ID, so the list alone was no use to them.

## [0.10.0] - 2026-12-24

Ships with TechLearn 0.14.0. All of this was planned for 1.0.0 and is breaking for a client of 0.9.0. 0.x makes no compatibility promise yet: the SPA in the same release already follows it.

### Changed

- **Errors** are RFC 9457 problem details (`application/problem+json`) from every service and from Kong, with the problem types in README section 5.2. `detail` is always a sentence. Clients act on `type`. (A-2; API-3, API-4)
- **A workflow action in the wrong state** answers `409` with type `invalid-transition`, not `422`. (A-8; API-29)
- **Lists** all take `page` and `per_page` (default 20, max 100) and answer `{data: [...], meta: {total, page, per_page, pages}}`. The shop's `items`, `page_size` and the asset library's `items` move into that shape; the asset library keeps its cursor in `meta.next_cursor`. The library's `limit` is `per_page`, and the audit list's too. Lists that had no paging (users, all tutorials, versions, progress, notifications, trash, MQTT brokers, series and their versions) get it, newest first. (A-6; API-8, API-17)

### Removed

What nothing used, from README section 11 (A-7):

- `POST /api/v1/users` and the `email.user_created` topic. Use the invitation instead. (API-12)
- `GET /api/v1/users/me`. Use `GET /api/v1/auth/me`. (API-11)
- `GET /api/v1/tutorials/categories`. Use `GET /api/v1/tracks`: `name` and `tutorial_count`.
- `GET /api/v1/mqtt/latest`. Use `/ws/mqtt`, which sends the latest value first.
- The `asset.uploaded` and `shop.product_*` topics, which nothing reads.
- The e-mail address in `user.created` and `user.invited`. (API-22)

## [0.9.0] - 2026-12-23

Ships with TechLearn 0.13.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- `GET /api/v1/series/{series_id}` and `POST /api/v1/series` answer with `author_gone`: whether the author's account was deleted.
- `user.deleted` carries the person's `email`, and notif-svc consumes it: it deletes the records of the e-mails sent to that address. An event without `email`, from before this release, changes nothing there.
- **Event metadata.** Every Kafka event carries `event_id`, `occurred_at` and `schema_version` (1), and has a message key: the entity's ID (none for `settings.*`). Consumers drop events they have already handled. A consumer that ignores unknown fields needs no change. (A-3; API-19)

### Changed

- `POST /api/v1/series/{series_id}/submit` accepts an admin when the author's account is deleted.
- `POST /api/v1/tutorials/{tutorial_id}/submit` accepts an admin when the author's account is deleted. `tutorial.submitted` then carries the admin's ID as `author_id`.
- `DELETE /api/v1/users/{user_id}` no longer archives the person's tutorials: they keep their status, and readers keep the published ones. It deletes the person's progress and notifications.
- `PUT /api/v1/progress/{tutorial_id}` and the `POST`s to `/api/v1/progress/{tutorial_id}/quiz`, `.../flashcards/{block_id}/progress` and `.../procedure/{block_id}/progress` answer `401` when they would start a record for an account that is gone.
- `GET /api/v1/assets`: `total` counts every match on every page, not only the ones from that page on. A cursor that is negative or too large answers `400`.
- `POST /api/v1/assets` answers `415` for an image that can't be read. A second upload of a video that isn't converted yet answers `status: pending` and is converted itself.
- `POST /api/v1/assets/{asset_id}/tags` answers `422` for a tag of only spaces.
- `asset.ready` and `asset.failed` carry the uploader's ID after a retry too. (API-21)
- `DELETE /api/v1/assets/{asset_id}` accepts authors, for their own uploads; `force` counts only for editors and admins. The `409` now rests on what is saved (kept versions, covers, series, tracks, shop products, the site's settings), and its `detail` has `places` beside `tutorials`. At most 60 a minute for each person.
- `GET /media/{asset_id}` answers `variant=original` for an image with its WebP copy. The upload itself is at `GET /api/v1/assets/{asset_id}/serve`, signed in.
- `variant=thumbnail` answers with a picture of a PDF's first page, or `404` if there is none; it used to answer with the PDF. `variant=w1920` is new.
- `POST /api/v1/assets` answers `415` for a JPEG of more than 51 million pixels, or another image of more than 20 million.
- `POST /api/v1/shop/products` accepts the `sku` of a deleted product.
- **Timestamps** are RFC 3339 in UTC with the offset (`Z` or `+00:00`) everywhere, including cached responses. A client that added the offset itself must stop. (C-4; API-2)
- **An ID that isn't well formed** answers `404` in every service: it was `400` in the shop, `422` for font pairings, and `500` for users, progress, tracks and MQTT brokers. (API-6)

### Fixed

- `GET /api/v1/assets` with `q` answered `500`.
- `GET /api/v1/assets/{asset_id}/refs` and the `409` of `DELETE /api/v1/assets/{asset_id}` name the tutorials that use the file. (DATA-3)
- An image's WebP copies, `image_width` and `image_height` follow the rotation in its EXIF data. Images uploaded before keep the copies they have until the release's repair script has run.
- Listing files no longer counts against the limit of 20 uploads a minute.

## [0.8.0] - 2026-12-22

Ships with TechLearn 0.12.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Changed

- `DELETE /api/v1/tutorials/{tutorial_id}` also deletes the tutorial's versions, readers' progress, the notifications about it and its editing lock. Workflow events about a tutorial that is gone no longer bring a notification.
- `PUT /api/v1/progress/{tutorial_id}` and the `POST`s to `/api/v1/progress/{tutorial_id}/quiz`, `.../flashcards/{block_id}/progress` and `.../procedure/{block_id}/progress` no longer create a record for a tutorial that doesn't exist, as after it was deleted: they answer `404` instead. The SPA ignores errors from these calls, so it needs no change.

### Fixed

- `GET /api/v1/mqtt/brokers/bridges/state` answers `connected` for a broker whose connection is open, however long its topics are quiet. It answered `disconnected` from two minutes after the last message.

## [0.7.0] - 2026-12-22

Ships with TechLearn 0.11.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- **Series** (PRD SER-1 to SER-10), in tutorial-svc under `/api/v1/series`, routed by Kong with 600 reads and 60 writes a minute per client address:
  - Public: `GET /series/published`, `GET /series/by-slug/{slug}`, `GET /series/for-tutorial/{tutorial_id}`.
  - Authors, editors and admins: `GET`/`POST /series`, `GET /series/addable-tutorials`, `GET /series/{series_id}`, `PUT /series/{series_id}/content` (409 when `base_version_number` isn't the latest), `GET /series/{series_id}/versions`, `GET /series/{series_id}/preview`, and the workflow `POST /series/{series_id}/submit|request-changes|approve|publish|unpublish|archive|push-live`. Admins: `DELETE /series/{series_id}`.
- `series` in the answer of `GET /api/v1/search`: up to 6 matching published series on page 1, an empty list on later pages and with a tag filter.

Series add no events.

### Changed

- `PUT /api/v1/tutorials/{tutorial_id}/page-tree` keeps only `schema_version`, `canvas_max_width` and `layout`; other top-level keys are dropped, not stored. `_save_type` other than `manual` or `autosave`, or a `_label` over 200 characters, is a `422`. The builder already keeps within these, so it needs no change.

## [0.6.0] - 2026-12-21

Ships with TechLearn 0.9.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- **Two-step sign-in** (ADR-0031). `POST /api/v1/auth/login/code` and `POST /api/v1/auth/login/setup` (`{challenge, code}`) finish a sign-in; `login/setup` also returns `recovery_codes`. For people who are signed in: `GET /api/v1/auth/second-factor` (`enabled`, `required`, `enrolled_at`, `recovery_codes_left`), and `POST` to `/second-factor/setup` (`{password, code?}`, returns a `SecondStep`), `/confirm` (`{challenge, code}`, returns `recovery_codes`), `/recovery-codes` and `/disable` (`{password, code}`). Admins: `POST /api/v1/auth/second-factor/reset` (`{user_id}`), 204. Kong limits the new POST routes to 10 a minute per address.
- `second_factor` (bool) in the user objects of user-svc: whether the person has an authenticator app.
- `email.account_notice` kinds `second_factor_on`, `second_factor_off`, `second_factor_reset`, `recovery_code_used`, `recovery_codes_new`, `second_factor_guessing`.

### Changed

- mqtt-svc subscribes only to the broker and topic pairs in use, not to `#`. `GET /api/v1/mqtt/brokers/topics`, `GET /api/v1/mqtt/brokers/payload-tail` and `GET /api/v1/mqtt/latest` cover only those pairs. A topic an author, editor or admin opens in `/ws/mqtt` is subscribed to within about 10 seconds, so its first value can take that long.
- The bridge state in `GET /api/v1/mqtt/brokers/bridges/state` can be `idle`: no topic of the broker is in use, so it isn't connected to. A client shows that state rather than treating it as unknown.
- **`POST /api/v1/auth/login` and `POST /api/v1/auth/invite/accept` may answer with a `SecondStep`** instead of a token: `{second_step: "code" | "setup", challenge, expires_in, secret, otpauth_uri}`, still 200, with no cookie. A client must check for `second_step` and finish at `login/code` or `login/setup`. Admins and editors always get one; others when they have turned two-step sign-in on.
- `POST /api/v1/auth/refresh` answers 401 for an admin's or editor's session that began without a second step, and ends it.
- Wrong second-step codes count towards the sign-in lockout per account and address (429).

## [0.5.0] - 2026-12-21

Ships with TechLearn 0.8.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- `POST /api/v1/auth/logout-all` (Bearer token) ends every session of the caller and deletes the cookies. Answers 204.
- `expires_in` (seconds, 900) in every answer that holds an `access_token`.
- `sid`, the session's ID, among the access token's claims.
- Kafka event `session.ended`: `user_id`, `session_id` (null for all of the person's sessions), `reason`. tutorial-svc closes the session's WebSockets.
- Close code `4401` on `/ws/notifications` and `/ws/mqtt`: the sign-in session that opened the socket has ended. Refresh; on a 401, sign in again.

### Changed

- **Access tokens last 15 minutes**, not 60, and are signed with EdDSA (Ed25519), with a `kid` header. A client that treats the token as opaque has only to refresh in time.
- **The refresh token is opaque**, no longer a JWT. Everyone signs in again once. A session ends 30 days after the sign-in, or 7 days after its last refresh; the cookie's `Max-Age` is what is left.
- **A replaced refresh token ends the session** when it is sent again more than 30 seconds after its replacement. Within 30 seconds it gets the same replacement, as before.
- A refused refresh deletes both cookies.
- `PUT /api/v1/users/{user_id}` that changes the role or deactivates, `DELETE /api/v1/users/{user_id}` and `POST /api/v1/auth/reset-password` end all of the person's sessions. (API-13)

## [0.4.0] - 2026-12-21

Ships with TechLearn 0.5.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- `GET /api/v1/tutorials/simulation-sites` (signed in) and `PUT /api/v1/tutorials/simulation-sites` (admins): the host names simulation blocks may show. `is_default` is true until an admin first saves the list.
- Topic `email.account_notice` (auth-svc to notif-svc, kept 1 day): `{email, kind}`, where `kind` is `account_exists` or `failed_sign_ins`.
- `/ws/mqtt`: without a ticket, or with a student's, only the broker and topic pairs that published tutorials use; any other topic closes the socket with `4003` after it opens. An author's, editor's or admin's ticket from `POST /api/v1/notifications/ws-ticket`, passed as `ticket`, opens any topic. A client stops retrying on `4003`.
- `GET /api/v1/mqtt/latest` needs a signed-in author, editor or admin: `401` without a token, `403` for other roles.

### Changed

- `events.asyncapi.yaml`: the Kafka server is Confluent Platform 7.9 (Kafka 3.9) in KRaft mode, without ZooKeeper. Topics, messages and the address `kafka:9092` are unchanged; nothing changes for a client.
- `POST /api/v1/mqtt/brokers` and `PUT /api/v1/mqtt/brokers/{broker_id}` answer `422` for a broker whose host isn't at a public internet address; `POST /api/v1/mqtt/brokers/{broker_id}/test` answers `status: error`. The bridge state can be `refused_address`. A client shows that state rather than treating it as unknown.
- `PUT /api/v1/tutorials/{tutorial_id}/page-tree` and restoring a version answer `422` when a simulation block's address isn't on one of those sites or a subdomain of one.
- `POST /api/v1/auth/register/pre` needs `age_confirmed: true`, and answers `422` without it. It answers `409` only for a taken username, with `detail` "Username already taken". An e-mail address that already has an account gets the same `202` as a new one, and no code is sent to it.
- `POST /api/v1/auth/login`: the lockout after 10 failures applies to the client address they came from, not to the account everywhere.

## [0.3.0] - 2026-12-21

Ships with TechLearn 0.4.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- `GET /media/{asset_id}` and `GET /api/v1/assets/{asset_id}/serve` take `variant=w640` and `variant=w960`: an image at most that wide, as WebP, for `srcset`. The first request makes it. Their ETag is the ID followed by `-w640` or `-w960`.
- `PUT /api/v1/settings/banners`: each slide takes an optional `media_position`, `top`, `center` or `bottom`, saying which part of a cropped picture stays in view. `GET /api/v1/settings/banners` returns it when set.
- Signing in, signing up, accepting an invitation and refreshing also set the cookie `tl_signed_in=1`, readable by scripts. Signing out deletes it with `refresh_token`. A client can skip `POST /api/v1/auth/refresh` when it is missing.

### Changed

- `POST /api/v1/auth/refresh`: refresh tokens carry a unique `jti`, so two issued in the same second differ. For 30 seconds after a token is replaced, sending it again answers `200` with the token that replaced it (unless that one was signed out) instead of `401`.
- `POST /api/v1/auth/logout`: also blocks any token that replaced the signed-out one in the last 30 seconds.

## [0.2.0] - 2026-12-20

Ships with TechLearn 0.3.0. 0.x makes no compatibility promise: the SPA in the same release already follows these.

### Added

- `GET /api/v1/search`: `meta.total_capped` is `true` when the count stopped at 1,000. Pages past that are empty. Each result carries `metadata.difficulty`.
- `PUT /api/v1/tutorials/{tutorial_id}` takes `slug`. `null` clears a field, except the title and the address. `metadata` fields that aren't sent are kept.

### Changed

- `PUT /api/v1/tutorials/{tutorial_id}` answers `403` to an author once the tutorial has been submitted, `409` for an address that is taken or can no longer change, and when the status changed meanwhile, and `422` for an unknown track, a bad difficulty, address or tag, or a text that is too long.
- `PATCH /api/v1/tutorials/{tutorial_id}/theme` follows the same rule: `403` to an author after submission, `409` when the status changed meanwhile.
- `POST /api/v1/tutorials` has the same limits, accepts only an existing track as `category`, and keeps the `metadata` it is sent. (API-14)
- `PUT /api/v1/tutorials/{tutorial_id}/page-tree` and restoring a version answer `422` for a block with an unsafe address, a property name or element name that could run as script, or an ID that isn't 1 to 64 letters, digits, `-` and `_`. Saving also refuses annotated code with more than 100 annotations, lines outside 1 to 5,000 or a colour that isn't `#rrggbb`.
- `PUT …/page-tree` accepts five more block types: `carousel`, `flashcard_deck`, `image_hotspot`, `comparison_table` and `annotated_code`.
- `GET /api/v1/search`, `GET /api/v1/tracks` and `GET /api/v1/tutorials/public/stats` can answer `503` when the database is busy. Try again in a moment.
- `GET /api/v1/search` refuses `per_page` below 1 with `422`. (API-17)

### Fixed

- Creating, changing or deleting a shop product answers at once. (API-1)
- `PUT /api/v1/tracks/{track_id}` no longer fails for names such as "C++". `tutorial_count` may be missing from its answer when counting takes too long. (API-28)

## [0.1.0] - 2026-12-16

The first specification. It describes the API and events as built at `07cb12e` and promises nothing beyond them: until 1.0.0 the SPA and the services ship together, and any release may change the contract.

### Added

- OpenAPI 3.1 for the nine services: 127 operations, generated from the code plus reviewed supplements (A-1), with roles, access rules, rate limits from `kong/kong.yml` and error responses.
- [ENDPOINTS.md](ENDPOINTS.md), the list of every operation.
- AsyncAPI 3.1 for 20 Kafka topics, 4 Redis channel patterns, the two WebSockets, the video progress stream and MQTT.
- The conventions, the change policy and 29 findings in [README.md](README.md).

### Known problems

The findings in README section 12. The ones a client meets most:

- Creating, changing or deleting a shop product never finishes (`504` after 60 seconds), although the change is saved. (API-1)
- Times have no time-zone offset. (API-2)
- Error bodies come in three shapes. (API-3)
