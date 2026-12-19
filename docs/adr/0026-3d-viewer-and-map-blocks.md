# ADR-0026: 3D model viewer and map blocks with model-viewer and Leaflet

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Not built |
| **Date** | 2026-12-15 |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | PRD BLK-2, PLT-4 |
| **Related** | EngSpec §7.1, §10.6. [ADR-0006](0006-page-content-as-json-page-tree.md), [ADR-0015](0015-pluggable-file-storage.md), [ADR-0021](0021-server-rendered-public-pages.md) |

## Context

PRD BLK-2 (year one, third of the additions) asks for a 3D model viewer block and an interactive map block. The EngSpec proposed Three.js and Leaflet; the TRD left the choice to the TAD. Constraints:

- Free and openly licensed, with no paid tiers (the reason PrimeVue is being removed, [ADR-0025](0025-vuetify-only-component-library.md)).
- Configurable from a block's settings panel, without code (PRD BLD-3).
- Small, and loaded only on pages that use the block.
- Rendered as a placeholder on the server ([ADR-0021](0021-server-rendered-public-pages.md)).

## Options considered

1. **`<model-viewer>` and Leaflet.** Google's `<model-viewer>` web component (Apache 2.0, built on three.js) shows glTF/GLB models with orbit, zoom, hotspots and lazy loading, set up with attributes. Leaflet (BSD-2-Clause) shows maps from raster tiles. Both are small to integrate.
2. **three.js and Leaflet** (the EngSpec). three.js (MIT) gives full control (custom scenes, exploded views, animation), at the cost of much more code and a bigger bundle.
3. **three.js and MapLibre GL.** Vector maps with 3D terrain (MapLibre GL is BSD-3-Clause); the heaviest option, and it needs a vector tile source.

## Decision

Option 1, decided by the product owner on 2026-12-15:

- **3D viewer block**: `@google/model-viewer`, showing a GLB model uploaded through `asset-svc`. The panel sets the camera, auto-rotation, background and hotspots.
- **Map block**: Leaflet, with markers, popups and the initial view set in the panel. The tile server's URL and its attribution text are platform settings (`settings-svc`), so the tile source can change without code.
- Both libraries load only when a page contains the block. On the server, both blocks render a placeholder.
- Each block follows the full block checklist (CLAUDE.md), including `KNOWN_BLOCK_TYPES` in `tutorial-svc`.

## Consequences

- No licence cost for the libraries. Licences: model-viewer Apache 2.0, three.js MIT, Leaflet BSD-2-Clause.
- **Map tiles may cost money, and the source is still open** (TAD section 17). OpenStreetMap's own tile servers allow only light use, with attribution; a busy public site needs a tile provider's free or paid plan, or self-hosted tiles.
- `asset-svc` must accept GLB uploads (`model/gltf-binary`), with a size limit, and check them by content like other types.
- `<model-viewer>` is a custom element: Vue must be told not to treat it as a component.
