# ADR-0016: Full-text search with a MongoDB text index, rebuilt from events

| | |
|---|---|
| **Status** | Accepted. Which version is indexed is amended by [ADR-0009](0009-publish-the-reviewed-version.md) |
| **Implementation** | Built; indexes only the published version since 2026-12-16 (ADR-0009) |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD READ-4; TRD PERF-5 |
| **Related** | EngSpec §9.5, §17. [ADR-0002](0002-services-by-domain-with-kafka-events.md), [ADR-0003](0003-one-shared-mongodb-database.md), [ADR-0006](0006-page-content-as-json-page-tree.md). `services/search-svc/` |

## Context

Readers search titles, descriptions, tags and the text inside tutorials, and filter by category, tag and difficulty (PRD READ-4). The text inside a tutorial is spread across the props of its blocks ([ADR-0006](0006-page-content-as-json-page-tree.md)). Memory on the server is tight.

## Options considered

1. **MongoDB's text index.** Already there; no extra server. English stemming, no typo tolerance, no prefix matching, one text index per collection.
2. **A search server** (Meilisearch, Typesense, OpenSearch). Better relevance, typo tolerance and highlighting; another container, its memory and keeping it in step.
3. **Atlas Search.** Not self-hosted.

## Decision

Option 1, as built:

- Each tutorial has a `search_text` field. On `tutorial.saved` and `tutorial.published`, `search-svc` extracts the text of the tutorial's page tree and stores it there. Only the props listed in `TEXT_BEARING_PROPS` count: hero, heading, paragraph, code block, quiz and timeline.
- One weighted text index covers title (10), tags (5), subtitle (3), description (2) and `search_text` (1). `user-svc` creates it.
- `GET /api/v1/search` (in `search-svc`) searches published tutorials only, filters by category, tags and difficulty, and sorts by text score.

## Consequences

- No extra server or memory.
- Search quality is basic: no typo tolerance, no "starts with" matching, English stemming only. Whether it meets TRD PERF-5 at 10,000 tutorials is not measured.
- **The text comes from the latest saved version**, not the published one, so text that hasn't been reviewed can make a published tutorial match (TAD RISK-6). [ADR-0009](0009-publish-the-reviewed-version.md) changes this to the published version.
- Text in most block types (callouts, notes, tables, tabs, accordions and others) isn't searched yet (PRD READ-4 partial).
- If an event is lost (RISK-14), the index stays stale until the next save.
- `search-svc` writes to `tutorials`, a collection it doesn't own ([ADR-0003](0003-one-shared-mongodb-database.md)).
- If search quality becomes a complaint, a search server is the next step; the extraction code can feed it unchanged.
