# ADR-0021: Render public pages on the server with a Vue render service

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Not built |
| **Date** | 2026-12-15 (PRD READ-6, TRD section 2.2) |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | PRD READ-6; TRD PERF-1, PERF-2, ENV-1 |
| **Related** | [ADR-0006](0006-page-content-as-json-page-tree.md), [ADR-0009](0009-publish-the-reviewed-version.md), [ADR-0025](0025-vuetify-only-component-library.md), [ADR-0026](0026-3d-viewer-and-map-blocks.md) |

## Context

Most readers arrive from search engines and shared links (PRD section 5). Today every page is built in the browser: the HTML that arrives holds an empty `<div id="app">`, and pages set only their browser title. Link previews and some search engines don't run JavaScript, so they see nothing. PRD READ-6 (a Must since 2026-12-15) requires public pages to arrive fully built, with a description, a preview image and a sitemap.

## Options considered

1. **A render service** using Vue's server renderer and the existing viewer components. One set of components; a new Node service to run.
2. **Pre-render at publish time** into static HTML files. Cheap to serve; pages with lists (home, tracks, shop) go stale, and every change needs a rebuild step.
3. **Rewrite the public site in Nuxt.** Mature SSR; a second application to keep in step with the SPA.
4. **Inject only meta tags** at nginx. Fixes link previews, not search content.

## Decision

Option 1, decided on 2026-12-15 (TRD section 2.2):

- A Node 26 service renders the home, track, series, tutorial and shop pages with Vue's server renderer, reusing the viewer components. nginx sends those paths to it, and falls back to the SPA's `index.html` if it fails. The browser then takes over the page (hydration).
- Each page's HTML includes its visible text, title, description, canonical address and preview image. A sitemap lists the public pages.
- HTML is cached per published version and dropped when a tutorial is published, pushed live or unpublished (from the `tutorial.*` events).
- Blocks that need a browser (Mermaid, pdf.js, live data, simulations, 3D models, maps) render a placeholder on the server.
- It needs about 200 MB, so it ships after the move to TechLearn's own server (TRD ENV-1).

## Consequences

- Viewer components must be safe to run on the server: no `window` or `document` when they are set up. Removing PrimeVue ([ADR-0025](0025-vuetify-only-component-library.md)) reduces that work.
- Page-tree migrations ([ADR-0006](0006-page-content-as-json-page-tree.md)) must run on the server too; sharing `utils/blockMigrations.ts` with the render service is the simplest way.
- The server's HTML and the browser's first render must match, or hydration warnings and flicker follow.
- Settled when the service is designed: whether it reads data through the public API or from `tutorial-svc` directly over the internal network, and where the cache lives. Reading MongoDB directly would widen the shared-database coupling ([ADR-0003](0003-one-shared-mongodb-database.md)) and should be avoided.
