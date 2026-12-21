# ADR-0010: Simulations and HTML embeds run in sandboxed frames

| | |
|---|---|
| **Status** | Accepted |
| **Implementation** | Built 2026-12-16 ([PR #16](https://github.com/tajay59/techlearn/pull/16)): the author's sandbox switch is gone; simulations must be https on another origin. Amended 2026-12-21 (#53, not merged): simulations only from the sites on an admin-managed list (Security SD-7). Amended 2026-12-21: embeds have no network access (see "Amendment"; the two-page frame is proposed, for the owner to accept) |
| **Date** | Frames for v1: before 2026-12-15 (EngSpec). Sandbox rule: 2026-12-15 (TRD SEC-7). Recorded 2026-12-15 |
| **Deciders** | tajay59 |
| **Requirements** | PRD BLK-1, PLT-2; TRD SEC-7 |
| **Related** | EngSpec §10.5, §22.4, §24. [ADR-0005](0005-access-token-in-memory-refresh-token-in-cookie.md), [ADR-0006](0006-page-content-as-json-page-tree.md). `frontend/src/components/viewer/ViewerBlock.vue`, `components/viewer/blocks/ViewerHtmlEmbed.vue` |

## Context

Tutorials include simulations (electronics, physics, embedded, signal, weather, control) from other sites, and the `html_embed` block lets authors write their own HTML, CSS and JavaScript. Both run code TechLearn didn't write, inside TechLearn's pages. The EngSpec chose frames for simulations in v1 and native simulations from v2 (§24).

Authors include invited outside instructors, and editors and admins open every tutorial in the builder to review it. Code that runs with TechLearn's origin can act with the session of whoever is looking, an admin included.

What runs today:
- **Simulation blocks**: an `<iframe>` whose `src` is the author's URL, with `sandbox="allow-scripts allow-same-origin allow-forms"`.
- **`html_embed`**: an `<iframe srcdoc>` built from the author's HTML, CSS and JS, with `sandbox="allow-scripts"` by default. The author can switch the sandbox off; the frame then has no `sandbox` attribute, and a `srcdoc` frame without one runs with TechLearn's own origin.

## Options considered

1. **Native simulations** written for TechLearn. Safe and consistent; a large body of work (EngSpec v2+).
2. **Frames, sandbox chosen per block by the author.** What exists; the author decides the security of every reader.
3. **Frames, with a fixed sandbox the author can't weaken.**

## Decision

Option 3. Simulations are embedded as frames in v1, as the EngSpec planned. The sandbox rule is TRD SEC-7:

- No content frame ever gets both `allow-scripts` and `allow-same-origin`. Together they let a frame whose content shares TechLearn's origin remove its own sandbox.
- `html_embed` frames are always sandboxed with `allow-scripts` only. The author's switch is removed, and stored trees that turned it off are rendered sandboxed anyway.
- Simulation frames get `allow-scripts allow-forms` (and `allow-popups` only if a simulation needs it), never `allow-same-origin`. Their `src` must be `https:` and on another origin than TechLearn's; the viewer refuses other URLs.

## Consequences

- An author's script, or a compromised simulation site, can't read the reader's session or call the API as them.
- Some simulation sites may need their own storage (cookies, `localStorage`), which a frame without `allow-same-origin` can't use. If one breaks, the fix is a reviewed list of simulation hosts, decided in a new ADR, not a per-author switch.
- Until this is built, an author who switches the sandbox off on an `html_embed` can run code with the session of any editor or admin who opens the tutorial (TAD RISK-7). This is the most urgent part.
- Native simulations (EngSpec §24.2) remain the long-term direction.

## Amendment 2026-12-21: HTML embeds without network access

Security SD-3 decided that an HTML embed does nothing on the network. It is built with two pages in `frontend/public/`, each with its own policy header from nginx:

- **`embed-code.html` runs the author's code.** Its policy allows inline scripts, `eval` and styles, and pictures, sound and video from TechLearn's media, `data:` and `blob:`. Requests to other sites, remote scripts and fonts, and form posts are refused.
- **`embed-frame.html` is what the block shows.** It holds `embed-code.html` in a frame and passes the code to it. Its `frame-src` allows only that page, and a page's `frame-src` also decides where its frames may go, so the author's code can't open another site there.

Both are sandboxed with `allow-scripts` only, by the frames' attributes and by the policies.

A `srcdoc` frame inside `embed-frame.html` was tried instead of the second page. It is as closed, but `#section` links broke the embed in Chromium and TechLearn's pictures didn't load in WebKit.

Consequences:

- Authors can't use libraries, fonts or pictures from other sites, or links to them, in an embed. The builder warns when the code seems to need another site.
- `embed-code.html` can't send `frame-ancestors 'self'`, because the page that frames it has no origin. Another site can frame it, and gets an empty page with no origin and no network access.
- The policies come from nginx, so Vite's dev server doesn't apply them. Check changes against the built site.
