# ADR-0008: Keep each saved version as a full snapshot; publish by pointing at one

| | |
|---|---|
| **Status** | Accepted. Which version is published is amended by [ADR-0009](0009-publish-the-reviewed-version.md) |
| **Implementation** | Built. Since P2-12, named, reviewed and published versions are kept for ever and the 50 newest others (Data Schema 13.2) |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD BLD-7, BLD-8, PUB-4; TRD CAP-2 |
| **Related** | EngSpec §18. `services/tutorial-svc/routers/pages.py`, `versions.py`, `publishing.py` |

## Context

Authors need history: compare two versions, restore an old one, never lose work (PRD BLD-7, BLD-8). Readers must keep seeing the published version while authors go on editing (PUB-4).

## Options considered

1. **Store diffs.** Small, but reading or restoring a version means replaying patches, and a bad patch corrupts everything after it.
2. **Store every version whole.** Simple reads and restores; more storage.
3. **Two documents, draft and published.** Simple to serve; no history.

## Decision

Option 2, as built:

- Each save inserts a document into `versions` holding the whole page tree, with `version_number` (the previous highest plus one), `type` (`manual` or `autosave`), an optional label and the author.
- Restoring copies an old tree into a new version, so history is never rewritten.
- `tutorials.published_version_id` points at the version readers get. The reader endpoint, `GET /tutorials/by-slug/{slug}/page-tree`, returns only that version.
- At most 50 autosave versions are kept per tutorial; manual saves are never pruned. (Amended by Data Schema D-1: versions that were named, reviewed, approved or published are kept for ever, and the 50 newest others, however they were saved.)
- A comparison is computed on request, block by block (`GET /versions/compare`).

## Consequences

- Reads and restores are simple, and a published tutorial is never affected by later saves.
- Storage grew with every manual save, without limit, until D-1 was built.
- `version_number` comes from a read followed by an insert, with no unique index, so two saves at the same moment could get the same number. The lock ([ADR-0007](0007-hard-editing-lock-in-redis.md)) makes this rare.
- The SPA saves to the server only when the author saves. Unsaved work is kept continuously in IndexedDB in the browser.
- **Tutorial metadata is not versioned.** Title, description, tags and theme are fields of `tutorials`; editing them on a published tutorial changes what readers see at once, without review (TAD RISK-6).
- `publish` and `push-live` take the latest version. [ADR-0009](0009-publish-the-reviewed-version.md) changes that.
