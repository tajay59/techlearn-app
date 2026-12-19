# ADR-0025: Vuetify is the only component library

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Partly built: 8 files and `main.ts` still use PrimeVue |
| **Date** | 2026-12-15 (TRD DEP-4) |
| **Deciders** | tajay59 (product owner) |
| **Requirements** | TRD DEP-4 |
| **Related** | EngSpec §7.1. [ADR-0021](0021-server-rendered-public-pages.md). `frontend/src/main.ts`, `frontend/src/styles/layers.css`, `.github/dependabot.yml` |

## Context

The SPA uses three styling systems together: Vuetify 4 (md3), PrimeVue 4 with the Aura theme, and Tailwind 4, with a CSS layer order to keep them apart. PrimeVue 5 and PrimeIcons 8 moved to a commercial licence (a licence key, and limits on the free tier), and `@primevue/themes` is deprecated. Vuetify is already the main library.

## Options considered

1. **Remove PrimeVue and PrimeIcons**; Vuetify only, with Tailwind for layout utilities.
2. **Stay on PrimeVue 4 and PrimeIcons 7** (the last MIT versions) indefinitely. No work; no updates either.
3. **Upgrade to PrimeVue 5** under its licence.

## Decision

Option 1. PrimeVue, `@primevue/themes` and PrimeIcons are removed. Toasts, the confirm dialog and the admin form inputs move to Vuetify; icons move to Iconify or Material Design Icons. New UI uses Vuetify only. Until the removal is finished, PrimeVue stays on 4.x and PrimeIcons on 7.x, and Dependabot ignores their newer majors.

## Consequences

- One component library and one design language (Design Brief, documentation index #7); a smaller bundle.
- Work: 8 files plus `main.ts` (PrimeVue setup, the Aura theme, the toast and confirmation services, `primeicons.css`), including the deprecated `InputChips` in `pages/admin/products.vue`.
- Fewer components to make safe for server rendering ([ADR-0021](0021-server-rendered-public-pages.md)).
- When finished: simplify the CSS layer order, remove the Dependabot ignore rule, and update CLAUDE.md.
