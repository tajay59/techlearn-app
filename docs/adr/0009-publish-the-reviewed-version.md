# ADR-0009: Publish exactly the version that was reviewed

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built 2026-12-16 ([PR #16](https://github.com/tajay59/techlearn/pull/16)). Editors review the pinned version at `/review/{id}` |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | PRD PUB-1 to PUB-5, READ-4 |
| **Related** | Amends [ADR-0008](0008-versions-as-snapshots-publish-by-pointer.md) and [ADR-0016](0016-search-with-mongodb-text-index.md). [ADR-0007](0007-hard-editing-lock-in-redis.md). `services/tutorial-svc/routers/publishing.py`. TAD sections 10.3 and 14 (RISK-5, RISK-6) |

## Context

PRD PUB-4: readers never see a tutorial, or a change, that hasn't been through review or been pushed live by an editor or admin.

The code doesn't guarantee that today:

- `publish` and `push-live` set `published_version_id` to the **latest saved** version, whatever it is.
- Saving is allowed in every status, including `in_review` and `approved`.

So after an editor approves, the author (or anyone holding the lock, TAD RISK-3) can save again, and the admin then publishes content nobody reviewed, without any sign that it changed. The search index has the same flaw: it is built from the latest saved version (RISK-6).

## Options considered

1. **Pin the reviewed version.** Record which version is under review; approve and publish act on exactly that version. Authors may go on editing; their new versions wait for the next review.
2. **Freeze during review.** Keep publishing the latest version, but refuse saves while the tutorial is `in_review` or `approved`. Simpler, but authors can't work during review.
3. **Leave it, and document the gap.**

## Decision

Option 1, decided by the product owner on 2026-12-15:

1. **Submit** (`draft` → `in_review`) records `workflow.review_version_id`: the latest version at that moment. Submitting with no saved version is refused (422).
2. **Review** screens show `review_version_id`, not the latest version.
3. **Approve** (`in_review` → `approved`) records `workflow.approved_version_id = review_version_id`.
4. **Publish** (`approved` → `published`) sets `published_version_id = approved_version_id`. It never falls back to the latest version.
5. **Request changes** clears `review_version_id` and `approved_version_id`.
6. **Push live** (editors and admins, on a published tutorial, PRD PUB-5) must name the version: the request carries the `version_id` the editor previewed, and that version becomes `published_version_id`. A request without one is refused (422).
7. **Saving stays allowed in every status.** A save never changes the version under review, the approved version or the published version.
8. **Search indexes `published_version_id`**, not the latest version (amends [ADR-0016](0016-search-with-mongodb-text-index.md)).
9. Each transition updates the tutorial only if it is still in the expected status (a conditional update), so two transitions at the same moment can't both succeed.

## Consequences

- PUB-4 holds for page content. Tutorial metadata (title, description, tags, theme) is still edited in place; making it go through review too is a separate change (RISK-6).
- The new fields are additive, so the previous release still runs against the database (TRD AVL-4).
- The review screen and the push-live action in the SPA must send or show the pinned version. The push-live request changes shape, so the frontend and `tutorial-svc` must be deployed together, which they are ([ADR-0018](0018-build-once-promote-by-tag.md)).
- Tutorials that are `in_review` or `approved` when this ships need `review_version_id` set once. Production had no tutorials on 2026-12-15.
- Who may lock and save (RISK-3) is a separate fix, but both are needed for PUB-4 to be trustworthy.
