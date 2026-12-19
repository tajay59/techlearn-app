# ADR-0006: Store tutorial content as a JSON page tree, never as HTML

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built |
| **Date** | Decided during the build, before 2026-12-15; recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD BLD-2, BLD-3, BLD-4, BLK-1, READ-4, READ-5 |
| **Related** | EngSpec §5 ("plain text only"), §9.1. [ADR-0010](0010-sandboxed-iframes-for-simulations-and-embeds.md), [ADR-0016](0016-search-with-mongodb-text-index.md), [ADR-0021](0021-server-rendered-public-pages.md). `services/tutorial-svc/models/page_tree.py`, `frontend/src/types/`, `frontend/src/utils/blockMigrations.ts` |

## Context

Authors build tutorials visually from blocks on a grid. Readers' browsers render them, on phones as one column. The search index needs their text. Block types and their settings change over time.

## Options considered

1. **HTML** produced by a rich-text editor. Familiar; any stored HTML is a cross-site scripting risk, and layout and structure are hard to change later.
2. **Markdown or MDX.** Good for prose; blocks such as live charts and quizzes become embedded components with their own syntax.
3. **Structured JSON blocks**, each rendered by its own viewer component.

## Decision

Option 3, as built. A tutorial's content is a page tree:

- `{schema_version, canvas_max_width, layout: Block[]}`
- each block: `{id, type, grid: {x, y, w, h} on 12 columns, display_order, visible, style, props, children}`

The SPA renders each `type` with its viewer component. Content is never stored or rendered as HTML, with one exception: the `html_embed` block runs author-written HTML inside a sandboxed frame ([ADR-0010](0010-sandboxed-iframes-for-simulations-and-embeds.md)).

`tutorial-svc` checks the shape of the tree and that every `type` is in `KNOWN_BLOCK_TYPES`. It doesn't check `props`. Blocks may carry their own `style`, which overrides the theme (PRD BLD-4). The SPA upgrades old trees when it loads them (`utils/blockMigrations.ts`, keyed by `schema_version`).

## Consequences

- Content can't carry stored scripts, except through `html_embed`.
- Text can be extracted for search ([ADR-0016](0016-search-with-mongodb-text-index.md)), and layouts can be reflowed for small screens.
- **Adding a block type touches eight places** (CLAUDE.md, "Adding a block type"). A type the frontend offers but the backend doesn't know makes the whole save fail with 422. Five types are in that state today: carousel, flashcard deck, image hotspot, comparison table and annotated code (PRD BLK-1).
- **`props` are not validated on the server.** Whatever the client sends is stored, so viewers must treat props as optional and untrusted.
- **Migrations run only in the browser.** Stored trees stay at their old `schema_version` until re-saved. Anything that reads trees on the server, today the search extractor and later the render service ([ADR-0021](0021-server-rendered-public-pages.md)), must cope with every version, or share the migration code.
