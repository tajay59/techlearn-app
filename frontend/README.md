# TechLearn web app

The Vue 3 single-page app: the public pages and the tutorial reader, the page builder, the review pages and the admin area. It talks to the services only through Kong, under `/api/v1`. Part of [TechLearn](../README.md).

## Contents

- [Run it](#run-it)
- [Stack](#stack)
- [Layout of `src/`](#layout-of-src)
- [Routing and access](#routing-and-access)
- [Signing in and calling the API](#signing-in-and-calling-the-api)
- [Stores, composables and utilities](#stores-composables-and-utilities)
- [Components](#components)
- [How the builder works](#how-the-builder-works)
- [Page trees and migrations](#page-trees-and-migrations)
- [Theme and styling](#theme-and-styling)
- [Rules](#rules)

## Run it

The backend must be running in Docker first (root [README](../README.md#quick-start)). Then:

```sh
npm ci            # installs exactly what package-lock.json pins
npm run dev       # http://localhost:5173
```

The dev server sends `/api` and `/media` to Kong on `localhost:8000`, and `/ws/` as WebSockets (`vite.config.mts`).

| Script | What it does |
|---|---|
| `npm run dev` | The Vite dev server, with hot reload |
| `npm run type-check` | `vue-tsc --noEmit` in strict mode. CI blocks on it |
| `npm run lint` | ESLint (`eslint.config.mjs`). CI blocks on its errors; warnings are listed debts |
| `npm run format`, `npm run format:check` | Prettier (`.prettierrc`): lay out the code, or only check it. CI blocks on the check |
| `npm run test`, `npm run test:watch` | The unit tests (Vitest, `src/**/*.spec.ts`), once or as you edit |
| `npm run test:coverage` | The unit tests, with the coverage thresholds of `vitest.config.mts`. CI blocks on it |
| `npm run build` | Type-check, then build into `dist/`. The nginx image serves `dist/` |
| `npm run preview` | Serve `dist/` locally |

`frontend/.npmrc` sets `legacy-peer-deps=true`, because `@vee-validate/zod` still declares a peer of zod 3. A clean `npm ci` fails without it; keep it.

## Stack

| Part | What it is |
|---|---|
| Vue 3.5, `<script setup lang="ts">` | Components, Composition API only |
| Vite 8 | Dev server and build |
| TypeScript, strict | Checked by `vue-tsc`, with `noUnusedLocals` and `noUnusedParameters` |
| unplugin-vue-router | Routes from the files in `src/pages/` |
| Pinia | State (`src/stores/`) |
| Vuetify 4 (md3 blueprint, auto-import) | The component library ([ADR-0025](../docs/adr/0025-vuetify-only-component-library.md)) |
| Tailwind 4 | Layout utilities |
| axios | HTTP, through `useApi()` only |
| zod and vee-validate | Form validation (`src/schemas/`) |
| Shiki, KaTeX, Mermaid, marked, DOMPurify | Code highlighting, maths, diagrams, Markdown and its sanitising. Some of these are still loaded from CDNs at runtime; roadmap P1-5 bundles them |

The CSS cascade layers that let Vuetify and Tailwind work together are declared in `src/styles/layers.css`.

## Layout of `src/`

| Path | What it holds |
|---|---|
| `main.ts` | Creates the app: Pinia, the router; loads Vuetify with the first page that uses it, and the theme |
| `App.vue` | The shell around every page |
| `pages/` | One file per route (next section) |
| `components/builder/` | The builder: canvas blocks, palette, drawer panels, version panel, recovery dialog |
| `components/viewer/` | How readers see each block |
| `components/admin/` | The admin area: its layout, table, dialog and row of figures, the panels of its larger pages, and `assets/` for the asset library |
| `components/shared/` | Pieces used in several places: the colour picker, the asset picker, the live-data status bar, an error boundary |
| `components/` (top level) | `SiteNav.vue`, `AppHeader.vue`, `AppIcon.vue` |
| `stores/` | Pinia stores |
| `composables/` | Reusable logic: the API client, assets, IndexedDB, code highlighting |
| `types/` | Shared types: `tutorial.ts` (the page tree and the `AnyBlock` union), `blocks/` (the props of each block type), `user.ts` (roles) |
| `utils/` | Block migrations, contrast and accessibility checks |
| `schemas/` | Form schemas (zod) |
| `styles/`, `assets/` | Global CSS, Tailwind, Vuetify settings, the layer order |
| `router/index.ts` | The router and its guard |
| `typed-router.d.ts` | Generated route types. Commit it with the page change that alters it |

## Routing and access

Every file in `src/pages/` is a route: `learn.vue` is `/learn`, `tutorial/[slug].vue` is `/tutorial/:slug`, `builder/[[tutorialId]].vue` is `/builder` or `/builder/:tutorialId`, `admin/users.vue` is `/admin/users`. There are 24 pages; the [App Flow Document](../docs/APD.md) lists them, who may open each, and how they connect.

A page declares who may open it in a `<route>` block at the top:

```vue
<route lang="json">
{ "meta": { "requiresAuth": true, "roles": ["admin"] } }
</route>
```

The guard in `router/index.ts` runs before every navigation. It calls `auth.init()`, which on the first navigation tries a silent token refresh. Then it sends a signed-out visitor to `/login?redirect=…` and someone without the role to `/`. These checks only shape the interface: every service checks the token and the role itself.

## Signing in and calling the API

- The **access token** is held only in memory, in `stores/auth.ts`. It is never written to `localStorage` or a cookie.
- The **refresh token** is an httponly, `SameSite=strict` cookie set by auth-svc. The page can't read it; the browser sends it to `/api/v1/auth/refresh`.
- **`composables/useApi.ts`** is the one axios instance (base URL `/api/v1`). It adds the access token to every request. On a 401 it refreshes once and retries; if that fails, it signs the person out. All API calls go through it.
- **WebSockets** never carry the access token. The notifications socket uses a single-use ticket that expires in 30 seconds (`stores/notifications.ts`).

## Stores, composables and utilities

| Store | Holds |
|---|---|
| `auth` | The signed-in person, their role and the access token; sign-in, sign-out, the silent refresh, accepting an invitation |
| `builder` | The page tree being edited: undo and redo, saving to IndexedDB and to the server, crash recovery, the editing lock and its heartbeat ([below](#how-the-builder-works)) |
| `builderUI` | Builder interface state shared between components, such as the image-hotspot pin being edited |
| `editorPrefs` | The author's builder preferences (collapsed sections, pinned fields), saved through user-svc; defaults if signed out or offline |
| `tutorial` | Tutorial metadata and the workflow actions (submit, approve, publish, push live…) |
| `mqtt` | Live-data subscriptions: one WebSocket per broker and topic, shared by every block that shows it, reconnecting unless closed on purpose |
| `notifications` | In-app notifications and their socket |
| `shop` | The product catalogue: filters, paging, cancelling outdated requests |
| `theme` | The admin-set theme from settings-svc, applied as four CSS custom properties at start-up |
| `fontPairing` | The font pairings authors can choose from; admins edit them |

| Composable | Does |
|---|---|
| `useApi` | The API client (above) |
| `useAssets` | The asset library: listing, uploading with progress, tags, trash |
| `useMediaUrl` | An asset's `/media/{id}` URL. `/media/` is public, so the URL carries no token |
| `useBuilderIDB` | The builder's IndexedDB store (`builder_idb`, one record per tutorial) |
| `useBlockPanel` | Shared logic for the builder's drawer panels: linked spacing, the raw JSON editor |
| `useShiki` | One shared Shiki highlighter for code blocks |

| Utility | Does |
|---|---|
| `blockMigrations.ts` | Upgrades old page trees to the current `schema_version` |
| `wcagContrast.ts`, `accessibilityChecks.ts` | Contrast ratios and WCAG levels, used by the builder's checks and the Theme page |

## Components

Each block type has three components, chosen by its `type` (for example `paragraph`, `mqtt_chart`):

| Role | Component | Chosen in |
|---|---|---|
| How readers see it | `components/viewer/blocks/Viewer<Type>.vue` | `components/viewer/ViewerBlock.vue` |
| How it looks on the builder's canvas | `components/builder/blocks/Builder<Type>.vue`, usually a thin wrapper around the viewer | `components/builder/BuilderBlock.vue` |
| Its settings in the builder's drawer | `components/builder/panels/DrawerPanel<Type>.vue`, with two tabs: Component and Container | `components/builder/BlockDrawer.vue` |

`components/builder/BuilderPalette.vue` holds each block's default props and default size. Adding a block type touches all of these and the backend: follow the checklist in [CONTRIBUTING, section 7](../docs/CONTRIBUTING.md#7-adding-a-block-type).

## How the builder works

`pages/builder/[[tutorialId]].vue` with `stores/builder.ts`:

1. **Load.** The page loads the tutorial's metadata, then the builder store checks IndexedDB for changes that were never saved to the server. If there are some, `BuilderRecoveryModal.vue` asks whether to resume them or load the server's copy; the local copy goes only once the server's has loaded.
2. **Lock.** The builder takes the tutorial's editing lock (`POST /tutorials/{id}/lock/acquire`). Only one person edits at a time. If someone else holds the lock, the builder opens read-only.
3. **Edit.** The builder keeps the blocks in one column, in order: each new block goes at the end, full width (`grid.w` 12), and dragging a block moves it, with the browser's own drag and drop. The reader sets each block's width from `grid.w`, as columns of a 12-column grid. Each change records an undo step (at most 50). Edits to a prop or a style are grouped while you type, 600 ms at a time. Every change is also written to IndexedDB, so a crash or a closed tab loses nothing on this device.
4. **Save.** "Save" sends the page tree to the server (`PUT /tutorials/{id}/page-tree`), which stores it as a new version. What the author changes while a save is under way stays unsaved. Until a save succeeds, changes exist only in this browser.
5. **Keep the lock.** Every 5 minutes a heartbeat renews the lock. If the lock has gone, the builder tries once to take it again; if someone else has it, editing stops and the author is told.
6. **Leave.** Leaving the page releases the lock. Closing the tab releases it with a `keepalive` request; if that fails, the lock expires on its own.

Submitting for review, approval and publishing act on saved versions, never on unsaved work ([ADR-0009](../docs/adr/0009-publish-the-reviewed-version.md)).

## Page trees and migrations

A tutorial's content is a page tree: `{ schema_version, layout: Block[] }`, where each block is `{ id, type, grid: {x, y, w, h}, display_order, visible, style, props, children }`. The types are in `src/types/tutorial.ts` and `src/types/blocks/`, and the shape is described in the [Data Schema](../docs/DATA_SCHEMA.md#6-the-page-tree). tutorial-svc checks every saved tree (`models/page_tree.py`) and refuses unknown block types with a 422.

The current schema version is `1.8`. When a change alters an existing block's props, add a step to `utils/blockMigrations.ts` and a new version, so that old tutorials still open. Old trees are upgraded when they are loaded.

## Theme and styling

- Admins set the brand colour, the corner radius and the site font on the Theme page. They are stored in settings-svc, and `stores/theme.ts` writes them as `--brand-light`, `--brand-dark`, `--brand-radius` and `--brand-font` at start-up. `assets/main.css` makes every other token from these; Vuetify's themes (`plugins/vuetifyTheme.ts`) and ECharts' (`utils/chartTheme.ts`) read the tokens.
- What a theme may be (contrast, radii, fonts) is in `utils/brandTheme.ts`, and settings-svc checks the same: change `tests/contracts/theme.json` with either.
- Corners: `rounded-brand` for cards, buttons, fields and panels, `rounded-chip` for chips and tags, `rounded-full` for dots and pills. In component CSS, `var(--brand-radius)` and `var(--chip-radius)`. Text on the brand colour is `text-brand-on`, not white.
- Icons: only `<AppIcon icon="…">`, with a [Material Symbols](https://fonts.google.com/icons) name (`_outline` for the outlined one). No other icon font or set, and no inline SVG for an icon. An icon-only button needs an `aria-label`. `src/test/icons.spec.ts` fails for a name the set doesn't have. Vuetify's own icons come from the same set (`plugins/vuetifyIcons.ts`).
- Tutorial fonts: what authors can choose is `FONT_OPTIONS` in `utils/tutorialFonts.ts`. To add one: its `@fontsource` package, both lists in that file, `tests/contracts/theme.json`, then `npm run tutorial-fonts`. Use `panels/FontField.vue` for a font field in the builder; it flags a font no longer offered.
- Dark values are ready under `[data-theme='dark']` in `main.css`, but nothing switches a page to them yet.
- Screens follow the Mainline design system in the [Design Brief](../docs/DESIGN_BRIEF.md): colours, radius, fonts and spacing come from its tokens, never from hex values or Tailwind's stock colour classes. `src/test/colours.spec.ts` fails for a stock colour outside the folders that are still to do.
- Native buttons, links and fields take their look from the utilities at the end of `styles/tailwind.css` (`btn btn-primary`, `field`, `link`, `skeleton`); `components/account/AccountPage.vue` is the card of the sign-in pages, and `shared/StatusChip.vue` shows a tutorial's status.
- Interface text is in British English, with the Design Brief's wording ("Sign in", not "Login").

## Rules

The frontend's coding rules are in [CONTRIBUTING, section 6](../docs/CONTRIBUTING.md#6-frontend-standards): Vuetify only, tokens only, API calls through `useApi()`, sanitised Markdown, no runtime CDNs, and WCAG 2.1 AA.
