# TechLearn: Design Brief

| | |
|---|---|
| **Product** | TechLearn: interactive engineering tutorials ([PRD](PRD.md)) |
| **Owner** | tajay59 |
| **Document status** | Draft 1, 2026-12-16. Records the product owner's decisions of 2026-12-16 (section 13). No questions remain open |
| **Describes** | The web app on `main` at `07cb12e` (2026-12-16, PR #16), and the approved design direction "B · Mainline" in [`designpages/`](../designpages/). Written from the code in `frontend/src/` (styles, stores, pages, blocks), `services/settings-svc` (theme, font pairings) and `services/notif-svc` (e-mails). Not checked in a browser: findings marked "probable" were read from the code. Contrast ratios were calculated with the WCAG 2.1 formula |
| **Related** | [PRD](PRD.md) · [TRD](TRD.md) · TAD · [Data Schema](DATA_SCHEMA.md) · [API and Event Specification](api/README.md) · [App Flow Document](APD.md) · [CLAUDE.md](../CLAUDE.md) · Documentation index #7 |

This document is the visual standard for TechLearn: its colours, type, spacing, icons and motion, how they reach every screen, how blocks and charts look, and how the product speaks. It is for designers, frontend developers and the product owner.

It describes the design **as decided**. Where today's code differs, the brief says so and names the finding (section 12). A pull request that adds a token, a block type or a screen pattern updates this document in the same pull request. Where this brief and the [Mainline handoff](../designpages/handoff-home.md) disagree, this brief wins; where this brief and the code disagree, the code is what runs today and the finding says what changes.

## Contents

1. [Reading this document](#1-reading-this-document)
2. [Direction: B · Mainline](#2-direction-b--mainline)
3. [Design tokens](#3-design-tokens)
4. [Light and dark mode](#4-light-and-dark-mode)
5. [Building UI: Vuetify and Tailwind](#5-building-ui-vuetify-and-tailwind)
6. [Screens](#6-screens)
7. [Blocks](#7-blocks)
8. [Data visualisation](#8-data-visualisation)
9. [Responsive design](#9-responsive-design)
10. [Accessibility](#10-accessibility)
11. [Voice and tone](#11-voice-and-tone)
12. [Findings](#12-findings)
13. [Decisions and defaults](#13-decisions-and-defaults)
14. [Coverage of the index's requirements](#14-coverage-of-the-indexs-requirements)

## 1. Reading this document

- **Tokens** are CSS custom properties such as `--b-ink`. Tailwind utilities generated from them, such as `bg-b-card`, are named where they exist.
- **Contrast** is written as a ratio such as 4.81:1. WCAG 2.1 AA needs 4.5:1 for normal text, 3:1 for large text (24 px, or 18.66 px bold) and 3:1 for the parts of controls and charts people need to see.
- **Light** and **dark** are the two colour modes (section 4).
- Findings are numbered `DES-n` (section 12), decisions `DD-n` and defaults chosen while writing `DC-n` (section 13). `FLOW-n` and `F-n` refer to the [App Flow Document](APD.md), `DATA-n` and `D-n` to the [Data Schema](DATA_SCHEMA.md), `RISK-n` to the TAD, and requirement IDs such as `BLD-4` to the [PRD](PRD.md).

## 2. Direction: B · Mainline

### 2.1 What Mainline is

Mainline is a **technical editorial** look: an engineering notebook that is calm, dense and precise. The prototype of a tutorial page ([`B _ Mainline.png`](../designpages/B%20_%20Mainline.png)) shows it best:

- **Cool neutral surfaces** with 1 px borders instead of shadows. Pages alternate bands of white (`--b-card`) and off-white (`--b-surface`), each closed by a border.
- **Three typefaces with fixed jobs:** Inter Tight for display headings, a sans-serif (Geist by default) for reading, and JetBrains Mono for everything that is data or metadata: kickers, slugs, SKUs, topics, units, dates, line numbers. **No serif in the interface.**
- **Mono kickers** above headings: short, uppercase, letter-spaced labels joined by " · ", such as `VUE · IOT · INTERMEDIATE`. System values in mono stay lowercase: `realtime-mqtt-vue3`, `plant/b1/+`, `qos 1`.
- **One accent colour**, the brand colour, used sparingly: the main button, links, the active tab, progress bars and focus rings. Status colours (green for live, amber, red) are used only for status.
- **Live data as instrument panels:** a header strip with a status dot and the topic, cells with an uppercase label, a large number and a mono unit.
- **Code as dark panels** with a header strip (dot, file name, language chip, copy).
- **Real content only:** no filler sections, no placeholder figures, no emoji.

### 2.2 Sources, and what this brief changes in them

| Source | Use it for | Superseded |
|---|---|---|
| [`handoff-home.md`](../designpages/handoff-home.md) | The home page's structure and measurements, the kicker and display classes, the banner, hero, stats, cards, footer | Its setup targets Vuetify 3 and Tailwind 3; the app runs Vuetify 4 and Tailwind 4 (section 5). Its 1,200 px content width is 1,280 px in the code (`max-w-content`). Its copy ("internal · engineering library", "at internal cost", "single-org") and figures are replaced (DD-1). Its banner media slots in browser storage are replaced by admin-managed banners (`GET /settings/banners`). Its Vuetify theme with hex colours is replaced by tokens (section 5.3) |
| [`home.html`](../designpages/home.html), [`learn.html`](../designpages/learn.html) | The home and Learn pages, clickable | As above |
| [`B _ Mainline.png`](../designpages/B%20_%20Mainline.png) | The tutorial reading page: header, section headings with mono numbers, note, code block, live-data cluster | Its blue progress bars become the brand colour; its 1,160 px text column is capped for reading (DC-6) |
| [`title-subtitle-config-spec.md`](../title-subtitle-config-spec.md) | The title and subtitle settings in the builder | Its breakpoints are aligned with the rest of the app (DC-10) |

## 3. Design tokens

### 3.1 How the theme reaches the page

```mermaid
flowchart LR
  A["Admin › Theme<br/>(pages/admin/theme.vue)"] -->|"PUT /settings {theme}"| S[("settings-svc<br/>settings document")]
  S -->|"GET /settings/theme<br/>(public, at boot)"| T["stores/theme.ts"]
  T -->|"source tokens on &lt;html&gt;"| C["CSS tokens<br/>assets/main.css<br/>light and dark"]
  C --> TW["Tailwind utilities<br/>bg-b-*, rounded-brand"]
  C --> V["Vuetify themes<br/>light, dark"]
  C --> E["ECharts theme"]
  S -->|"read when sending"| M["notif-svc e-mails"]:::planned
  classDef planned stroke-dasharray:5 5
```

**As built.** `stores/theme.ts` loads the theme at boot, and the Theme page shows an unsaved one, through the same function.

- The store writes only **source tokens** as inline custom properties on `<html>`: `--brand-light`, `--brand-dark`, `--brand-radius` and `--brand-font`. `utils/brandTheme.ts` reads them from what is stored.
- CSS resolves them per mode into `--brand-primary`, `--brand-on` (text on the brand colour) and `--focus-ring`. Inline values on `<html>` beat any stylesheet rule, so writing `--brand-primary` directly would stop dark mode from changing it.
- Tailwind's own radius classes (`rounded-lg` and the like) and the components' own CSS give the brand radius too; only `rounded-full` stays round.
- The same tokens feed the two Vuetify themes (`plugins/vuetifyTheme.ts`) and ECharts' theme (`utils/chartTheme.ts`, one function that reads the tokens of the mode the chart is in).
- The dark values are in `assets/main.css` under `[data-theme='dark']`. Nothing sets that attribute on a page yet: only the Theme page's dark preview uses it, on itself.

**Still to do.** notif-svc reads the light brand colour from the settings document when it sends an e-mail (DES-14).

**What older releases stored.** `"Inter"` and `"8px"` were stored for every site before 0.15, without anyone choosing them and without effect, so they are read as the defaults (Geist, 6 px). A brand colour that fails the check is kept until an admin changes it; the Theme page then offers the nearest shade. The other colours of the old theme (`background`, `surface`, `text_primary`, `hero_bg` and so on) are still stored but have no effect: the palette is fixed (DD-3).

### 3.2 Colour

The neutral palette is fixed: admins can't change it (DD-3). Text tokens are checked against the three surfaces they appear on. ✗ marks a pairing that fails AA: don't use it for text.

| Token | Use | Light | Dark (DC-3) |
|---|---|---|---|
| `--b-surface` | Page background, alternate bands | `#f8f9fb` | `#0f1217` |
| `--b-surface-2` | Chips, header strips, table headers, hover | `#ededed` *(DD-11)* | `#1b2028` |
| `--b-card` | Cards, bands, panels, inputs | `#ffffff` | `#161a21` |
| `--b-border` | Borders and dividers | `#e4e7ed` | `#2a303a` |
| `--b-border-2` | Stronger borders, hover and input borders | `#bcc7d9` *(DD-11)* | `#3a414d` |
| `--b-sky` *(new, DD-11)* | Highlights and selected fills, with navy or ink text on top (in dark mode ink or ink-2, not muted). **Not for text** | `#80b5d7` | `#1f4259` |
| `--b-mauve` *(new, DD-11)* | The background of one featured panel per screen | `#e6dfe4` | `#2c2630` |
| `--b-ink` | Headings, body text | `#0e1116` | `#e8ebf0` |
| `--b-ink-2` | Secondary body text, nav links | `#2b323d` | `#c9ced6` |
| `--b-muted` | Descriptions, kickers, metadata | `#5b6573` | `#a0a8b4` |
| `--b-subtle` *(new, DD-2)* | The quietest text: captions, timestamps, min and max labels | `#6b7380` | `#8b94a1` |
| `--b-faint` | Decoration only: disabled icons, separators, stripes. **Not for text** | `#9aa1ac` | `#5a6370` |

| Text token | Light: on surface / card / surface-2 | Dark: on surface / card / surface-2 |
|---|---|---|
| `--b-ink` | 17.95 / 18.91 / 16.15 | 15.70 / 14.60 / 13.69 |
| `--b-ink-2` | 12.26 / 12.91 / 11.03 | 11.87 / 11.03 / 10.35 |
| `--b-muted` | 5.61 / 5.91 / 5.05 | 7.82 / 7.27 / 6.82 |
| `--b-subtle` | 4.54 / 4.78 / **4.09 ✗** | 6.12 / 5.69 / 5.33 |
| `--b-faint` (why it isn't used for text) | **2.47 ✗ / 2.60 ✗** / — | — |

On the dark sky, ink is 8.87:1, ink-2 6.70:1 and muted **4.42 ✗**; on the dark mauve, ink is 12.31:1, ink-2 9.31:1, muted 6.14:1 and subtle 4.80:1.

**Brand colour.** One brand colour per mode. Since 2026-12-20 the default is **navy `#133250`** (DD-11): white on it is 13.13:1, and as text it is 12.46:1 on `--b-surface`, 13.13:1 on `--b-card` and 11.21:1 on `--b-surface-2`. Its dark value is `#4e93d5`: 5.77:1 on the page, 5.36:1 on cards, 5.03:1 on chips, and dark text on it at 5.82:1.

- **Light:** white text on it, and the colour as text on `--b-surface`, reach 4.5:1. The other presets pass by a small margin and reach only 4.1:1 on `--b-surface-2`, so brand-coloured text doesn't go on chips or header strips: use `--b-ink` there.
- **Dark:** derived automatically (DD-9). The Theme page keeps the brand colour's hue and raises its lightness until it reaches 5:1 against all three dark surfaces and 5:1 with `--b-ink` (dark) text on it. The 5:1 target leaves a margin over AA. An admin can pick another dark value, and it must pass the same checks.
- `--brand-on` is white in light mode and `--b-ink` (`#0e1116`) in dark mode.

**Theme page presets** (DD-2), each passing with white text and on the page background, with its derived dark value. A shade keeps the hue and saturation (HSL) and changes the lightness by 0.1% at a time:

| Preset | Light | White on it / on page | Dark (derived) | On page / card / chip / dark text on it |
|---|---|---|---|---|
| Navy (default, DD-11) | `#133250` | 13.13 / 12.46 | `#4e93d5` | 5.77 / 5.36 / 5.03 / 5.82 |
| Green | `#1b8254` | 4.81 / 4.56 | `#22a268` | 5.75 / 5.35 / 5.01 / 5.80 |
| Blue | `#1469f4` | 4.82 / 4.58 | `#4c8df7` | 5.77 / 5.37 / 5.03 / 5.82 |
| Terracotta | `#b15a26` | 4.82 / 4.57 | `#d5753b` | 5.75 / 5.35 / 5.01 / 5.80 |
| Purple | `#8250f5` | 4.76 / 4.52 | `#9e77f7` | 5.75 / 5.35 / 5.01 / 5.80 |
| Near-black | `#111111` | 18.88 / 17.93 | `#8f8f8f` | 5.80 / 5.39 / 5.06 / 5.85 |

**Status colours** (DC-16). They mean the same thing everywhere: callouts, live-data status, quiz results, form errors, thresholds. Each has a strong colour (text, icons, dots, borders) and a tint (backgrounds). Every strong colour passes 4.5:1 on cards and on its own tint, and `--b-ink` passes on every tint.

| Token | Meaning | Light strong / tint | Dark strong / tint | Strong on card, light / dark |
|---|---|---|---|---|
| `--st-info` | Note, information | `#1f5fcc` / `#eef4ff` | `#7aaeff` / `#15233b` | 5.89 / 7.75 |
| `--st-success` | Live, correct, done, tip | `#1b7a48` / `#ecf7f0` | `#55c48f` / `#12291f` | 5.35 / 8.04 |
| `--st-warning` | Warning, connecting, stale data | `#9a5700` / `#fff5e3` | `#f0b44c` / `#2d2413` | 5.62 / 9.42 |
| `--st-danger` | Danger, error, wrong, disconnected | `#c0262d` / `#fdeeee` | `#ff8585` / `#33191b` | 5.90 / 7.43 |

The handoff's rule stays: **the "live" dot is the success green, not the brand colour**, so a site whose brand colour is red doesn't look as if it is in alarm.

### 3.3 What admins may change (DD-2, DD-3, DD-9)

Built. settings-svc checks the same rules on the server (`models/theme.py`); `tests/contracts/theme.json` holds both sides to one list.

| Setting | Theme page control | Rule |
|---|---|---|
| Brand colour, light | Six presets and a custom colour | Refused if white text on it or it on `--b-surface` is under 4.5:1; the page offers the nearest passing shade, keeping the hue |
| Brand colour, dark | Derived; can be changed. Stored only if an admin chose one | Refused unless it passes 4.5:1 on the three dark surfaces and with dark text on it |
| Corner radius | 0, 3, 6, 10, 16 or 24 px (default 6) | Applies to cards, buttons, inputs, panels and blocks. Chips, tags and badges use the smaller of the radius and 4 px |
| Site font | A short list of sans-serif fonts that suit Mainline: **Geist** (default), Inter, IBM Plex Sans, Source Sans 3 and Public Sans | Display stays Inter Tight and mono stays JetBrains Mono. Serif and mono fonts are not offered for the site |

The fake "broadcast 248" counter on the Theme page is removed (DES-4), and its colour readout shows real values (DES-15).

### 3.4 Typography

**Fonts.** All are served by TechLearn itself, not by Google (DD-4). They are subset to Latin and Latin Extended and use `font-display: swap`.

| Role | Font | Weights | Licence |
|---|---|---|---|
| Display: headings, large numbers | Inter Tight, with `ss01` and `cv11` and `-0.02em` tracking (the `.display` class) | 500, 600, 700 | SIL OFL 1.1 |
| Reading and interface | The site font, default Geist | 400, 500, 600, 700 | SIL OFL 1.1 |
| Data, metadata and code | JetBrains Mono | 400, 500, 600 | SIL OFL 1.1 |

**Type scale** (DC-5). The sizes come from the handoff and the tutorial prototype. Below 600 px the display sizes step down.

| Token | Font | Desktop size / line height | Below 600 px | Use |
|---|---|---|---|---|
| `display-1` | Display 600 | 52 / 1.04 | 34 / 1.1 | Home hero; tutorial title |
| `display-2` | Display 600 | 32 / 1.15 | 26 / 1.2 | Tutorial section headings (with a mono number) |
| `display-3` | Display 600 | 28 / 1.2 | 24 / 1.2 | Page section headings: "Fresh from the team", admin page titles |
| `display-4` | Display 600 | 20 / 1.3 | 18 / 1.3 | Sub-headings, large card titles |
| `title` | Display 600 | 15 / 1.35 | 15 / 1.35 | Card titles, dialog titles |
| `body-lg` | Site font 400 | 18 / 1.7 | 17 / 1.65 | Tutorial reading text |
| `lead` | Site font 400 | 16 / 1.55 | 16 / 1.55 | Subtitles, hero text |
| `body` | Site font 400 | 14 / 1.55 | 14 / 1.55 | Interface text, descriptions |
| `body-sm` | Site font 400 | 13 / 1.5 | 13 / 1.5 | Table cells, helper text |
| `kicker` | Mono 500, uppercase, `0.06em` | 11 / 1.3 | 11 / 1.3 | Kickers, column headings, cell labels |
| `meta` | Mono 400 | 12 / 1.4 | 12 / 1.4 | Slugs, SKUs, topics, dates, units |
| `code` | Mono 400 | 13.5 / 1.6 | 13 / 1.6 | Code blocks, inline code |
| `data` | Display 600, `tabular-nums` | 40 / 1 | 32 / 1 | Live values; 26 px in compact clusters |

- **Nothing below 11 px.** The handoff's 9–10.5 px labels (slide chips, footer) move to 11 px.
- **Numbers that change or line up** (live values, prices, tables, progress) use tabular figures.
- **Reading width:** text blocks cap their lines at 72 characters, even in a full-width block (DC-6). Code, tables, charts and images can use the block's full width.

### 3.5 Tutorial fonts and font pairings

Authors can give one tutorial its own heading and body fonts (`tutorials.theme`, PRD BLD-5). Inside a tutorial the canvas sets `--tutorial-heading-font` and `--tutorial-body-font`, and blocks inherit them unless a block sets its own font. The **font-pairing explorer** in the builder (`FontPairingExplorer.vue`) suggests a partner for a chosen font from scored pairs that admins manage in settings-svc (`/font-pairings`, 16 pairs seeded).

The picker offers a curated list (DD-4, DC-7), self-hosted, and a page loads only the fonts its tutorial uses. The list is `FONT_OPTIONS` in `utils/tutorialFonts.ts`, held to `tests/contracts/theme.json` together with the seeded pairs. Until P2-2 the picker offered 65 fonts, including novelty scripts such as Alex Brush, UnifrakturCook and Jim Nightshade (DES-13):

| Group | Fonts |
|---|---|
| Sans-serif | Geist, Inter, IBM Plex Sans, Source Sans 3, DM Sans, Public Sans, Open Sans, Lato, Roboto, Nunito, Montserrat, Poppins, Space Grotesk |
| Serif (tutorial content only) | Source Serif 4, Merriweather, Lora, Crimson Pro, Libre Baskerville, Roboto Slab, Zilla Slab |
| Monospace | JetBrains Mono, Fira Code, Source Code Pro, Ubuntu Mono |
| System (nothing to download) | Georgia, Courier New |

- All are free to self-host: SIL Open Font Licence 1.1, Apache 2.0, or the Ubuntu Font Licence. Each font's licence file ships with its font files.
- A block that already uses a dropped font falls back to the generic family in its stack (for example `cursive`), and the builder flags it: on the block in the canvas, in the block's font field, and at the Fonts button and in the explorer for a tutorial's own fonts. Nothing stored changes, so an author can keep the old choice until they pick another.
- Pairs that name a dropped font are hidden from the explorer. They stay stored, and Admin › Settings › Font pairings marks them.
- Adding a font to the list is a code change: font files, licence and the list.

### 3.6 Spacing, layout, radius and elevation

- **Spacing:** Tailwind's 4 px scale. Common steps: 8, 12, 16, 20, 28, 40, 48 and 64 px.
- **Page rails:** content is at most 1,280 px wide (`max-w-content`), with side padding of 28 px from 960 px up, 20 px from 600 px and 16 px below.
- **Bands:** each page section is a full-width band (`bg-b-card` or `bg-b-surface`) closed by a `border-b-border` line, with 40–64 px of vertical padding.
- **Cards:** 1 px `--b-border`, `--brand-radius`, padding 12–18 px, no shadow. On hover, the border becomes `--b-border-2`.
- **Radius:** `rounded-brand` everywhere a container has corners; chips use the smaller of the radius and 4 px; dots and avatars are round.
- **Elevation:** none on the page itself. Shadows are only for things that float over the page: menus and tooltips (`elevation-2`), dialogs and the builder's drag preview (`elevation-3`), toasts (`elevation-4`). In dark mode, floating things get a `--b-border-2` border as well, because shadows don't show on dark backgrounds.

### 3.7 Icons

- **One set:** Material Symbols, through the `AppIcon` component, bundled with the app so that no icon is fetched from Iconify's servers (DD-4, DC-8). Licence: Apache 2.0.
- The Material Design Icons font, PrimeIcons and the inline SVG strings copied into admin pages are gone (P2-2). Vuetify draws its own icons (a select's arrow, a chip's cross) from the same set, through `plugins/vuetifyIcons.ts`.
- SVG drawings that are no icons stay inline: the logo, QR codes, sparklines and the chart and gauge sketches of the live-data blocks.
- **Sizes:** 16 px in dense lists and buttons, 20 px by default, 24 px in navigation.
- Icons inherit `currentColor`. An icon-only button always has an `aria-label`.
- The logo mark (the rounded square with a tick) stays an inline SVG filled with `--brand-primary`.

### 3.8 Motion

Motion explains a change; it never decorates (DC-11).

| Kind | Duration | Easing |
|---|---|---|
| Hover, press, colour changes | 120 ms | ease-out |
| Menus, tooltips, toasts appearing | 160 ms | ease-out |
| Drawers, dialogs, panels | 220 ms | ease-out to open, ease-in to close |
| Banner slide change | 500 ms fade | ease |

- **Reduced motion:** when the system asks for reduced motion (`prefers-reduced-motion: reduce`), movement is replaced by an instant change or a plain fade:
  - carousels don't advance by themselves;
  - status dots don't pulse;
  - charts draw without animation;
  - the serial monitor's typing effect shows each line at once.
- **Anything that moves by itself for more than 5 seconds has a visible pause button** (WCAG 2.2.2). That includes the home banner, which today pauses only while the mouse is over it (DES-8).
- Live data updates without animation, so values don't appear to slide.

## 4. Light and dark mode

**Decided (DD-5):** light and dark from the first release, following the device's setting.

- **Switching** (DC-4):
  - The site header has a switch, for everyone, with three choices: System (the default), Light and Dark. The account menu has it too.
  - The choice is kept in the browser. For signed-in people it is also saved in their preferences, so it follows them to another device.
- **Mechanism:**
  - One composable sets `data-theme="light|dark"` on `<html>` and the Vuetify theme (`light` or `dark`) together.
  - The CSS tokens (section 3.2) and Tailwind's `dark:` variant follow `data-theme`.
  - The mode is applied before the app mounts, from a small inline script in `index.html`, so pages don't flash white.
- **Every colour goes through a token.** Hex codes are allowed only in the token file, the Vuetify and ECharts theme set-up and the e-mail template. A component with a hard-coded colour can't follow the mode (DES-9, DES-12).
- **Code blocks keep the theme their author chose** (21 Shiki themes, 7 of them light) in both modes. In dark mode a code block gets a `--b-border-2` border, because a dark code theme on a dark page is barely distinguishable (`#1e1e1e` on `#0f1217` is 1.13:1).
- **Authors' own colours (DD-8):**
  - A free colour may have a dark value set by the author.
  - Without one, the app derives it: same hue, lightness adjusted until the text on it, or it as text, passes AA against the dark background.
  - The builder has a dark preview next to Desktop, Tablet and Mobile, and the contrast check runs in both modes (section 7.1).
- **Images and video** are not changed. Transparent images with dark lines can be given a light backing in the block's settings ("Show on a light panel in dark mode").
- **HTML embeds and simulations** run in sandboxed frames, outside the theme. They follow dark mode only if their own CSS uses `prefers-color-scheme`; the builder says so in their settings panel.
- **E-mails are light only** (section 11.4).

## 5. Building UI: Vuetify and Tailwind

### 5.1 The CSS layer order

`src/styles/layers.css` declares the order in which the two systems' CSS apply; a later layer wins:

| # | Layer | Contains |
|---|---|---|
| 1 | `tailwind-theme` | Tailwind's theme variables |
| 2 | `tailwind-reset` | Tailwind's preflight (base reset) |
| 3 | `vuetify-core` | Vuetify's base styles |
| 4 | `vuetify-components` | Vuetify's component styles |
| 5 | `vuetify-overrides` | Vuetify's override rules |
| 6 | `vuetify-utilities` | Vuetify's theme colour classes (`bg-primary`, `text-error` …, `theme.utilities` in `plugins/extras.ts`); its other utility classes are not built (`$utilities: false`) |
| 7 | `tailwind-utilities` | Tailwind utilities, so `class="p-4"` beats a Vuetify component's padding |
| 8 | `vuetify-final` | Vuetify's last-word rules |

Nothing sits outside the layers but the app's own component styles.

### 5.2 Which to use

| Need | Use | Not |
|---|---|---|
| Page layout, grids, spacing, type, colour | Tailwind utilities with the tokens: `bg-b-card`, `text-b-muted`, `border-b-border`, `rounded-brand`, `max-w-content`, `font-mono`, `display` | Vuetify's grid (`v-container`, `v-row`, `v-col`); Tailwind's stock palette (`text-gray-400`, `bg-blue-500`), which `src/test/colours.spec.ts` keeps out (DES-9) |
| Interactive controls: buttons, text fields, selects, checkboxes, menus, dialogs, tabs, lists, navigation drawers, tooltips, snackbars, data tables | Vuetify components | Another component library; hand-built controls without keyboard support |
| The same controls where a native element does the whole job: a link that looks like a button, a button in a list row, a short form, any control on a page that doesn't load Vuetify (home, Learn, search, shop) | The element itself with the utilities of `styles/tailwind.css`: `btn` with `btn-primary`, `btn-quiet`, `btn-danger`, `btn-icon` or `btn-sm`; `field`, `field-sm` and `field-label`; `link`; `skeleton` while loading; `panel` for a bordered card, `pick` for a filter, `tab` for a tab, `count` for a number beside a word, `kicker` for a group heading, `data-table` for a table | A `<div>` with a click handler; the same classes written out again on each page |
| Icons | `AppIcon` | `mdi-*` classes, `pi pi-*`, inline SVG strings |
| Charts and gauges | ECharts through a shared `useChart` composable (section 8) | Highcharts, ApexCharts |

New components use only Vuetify and Tailwind. The screens move to the tokens area by area (DD-7). `src/test/colours.spec.ts` lists the folders still to do; the list may only get shorter, and a stock colour anywhere else fails the test.

### 5.3 Vuetify set-up

**As built** (DC-12; `plugins/vuetifyTheme.ts` and `plugins/extras.ts`): the two themes and the defaults below. The dark theme is registered, but no page uses it yet. Vuetify builds its theme colour classes (`theme.utilities`), so a theme name such as `color="primary"` or `type="warning"` takes the theme's colour. It doesn't build its palette (`$color-pack: false`), so a palette name such as `grey-lighten-2` styles nothing; components use a token instead (`color="var(--b-surface)"`). Colours that authors type go through `composables/useThemeColour.ts`, which handles both kinds of name. In the tutorial canvas, tonal buttons, chips and alerts tint with 8% of their colour instead of Vuetify's 12%, so the status colours on them pass 4.5:1 on cards and on the page.

- Two Vuetify themes, `light` and `dark`, built at boot from the tokens: `primary` = `--brand-primary`, `on-primary` = `--brand-on`, `surface` = `--b-card`, `background` = `--b-surface`, `on-surface` = `--b-ink`, `error` = `--st-danger`, `success`, `warning` and `info` = the status colours.
- They are rebuilt when the admin changes the theme.
- The `md3` blueprint's shape defaults are replaced by TechLearn's own:

| Component | Defaults |
|---|---|
| `VBtn` | `variant: 'flat'`, `rounded: 'brand'`, no elevation, no uppercase |
| `VCard` | `rounded: 'brand'`, `elevation: 0`, `border: true`. Not `VSheet`: the builder uses it as a plain wrapper, which would draw boxes in boxes |
| `VAlert`, `VBtnGroup`, `VExpansionPanels` | `rounded: 'brand'` |
| `VTextField`, `VSelect`, `VTextarea`, `VAutocomplete`, `VCombobox`, `VNumberInput`, `VFileInput` | `variant: 'outlined'`, `density: 'comfortable'`, `rounded: 'brand'` |
| `VChip` | `variant: 'tonal'`, `size: 'small'`, `rounded: 'chip'` |
| `VCheckbox` | `color: 'primary'` |
| `VDialog`, `VMenu` | Their card or list: `rounded: 'brand'`, `elevation: 3`, no border. A border in dark mode comes with dark mode |

`rounded: 'brand'` gives Vuetify components the `rounded-brand` class, which Tailwind defines from `--brand-radius`; `'chip'` gives `rounded-chip`, the smaller of the radius and 4 px. A default is only that: a component that names its own variant or density keeps it.

### 5.4 Messages, questions and fields

PrimeVue is gone (P2-3, TRD DEP-4, [ADR-0025](adr/0025-vuetify-only-component-library.md)). What it did:

| Need | Use |
|---|---|
| A short message about what just happened | `useToast().add({ severity, summary, detail, life })` over Vuetify's snackbar queue (`ToastHost.vue`), at the bottom right; at the top on a phone, where the buttons are at the bottom. An error is announced at once (`role="alert"`), the others politely. A message waits while it is pointed at or focused, and a Close button ends it |
| A question before something that can't be undone | `await useConfirm()({ title, message, accept, danger })`, which opens a `VDialog` (`ConfirmHost.vue`) and resolves to true or false. With `danger`, the button is red and Cancel has the focus. Escape and a click beside it mean no |
| A form in a dialog | `VDialog`, `persistent` where a click beside it would lose typed text, with `useFocusReturn` so that the focus goes back to the button that opened it |
| Fields | `VTextField`, `VTextarea`, `VNumberInput`, `VSelect`, and `VCombobox` with chips for lists of words, each with a visible label tied to it and its error in `error-messages` |

## 6. Screens

Mainline is the standard for **every screen and e-mail** (DD-7). Screens move over as they are next changed; the [App Flow Document](APD.md) lists what each screen does.

| Screens | Pattern |
|---|---|
| **Public pages:** home, Learn, search, shop | Bands as in the handoff. Kicker + display heading + mono "all n →" link at the top of each section. Cards on `--b-card`. Real figures only: the tutorial count, learners, reading hours and authors come from `GET /tutorials/public/stats`. Uptime, version, build and status appear only if they are measured, and are otherwise left out (DD-1). The cart and checkout go (APD F-4) |
| **Tutorial page** | Built. `display-1` title, `lead` subtitle, description, then the facts in one mono row under a hairline (track, level, read time, published date, tags, how far the reader is; no kicker above the title), then the blocks on the tutorial canvas. Author and "copy link" are still to come. A thin brand-coloured reading-progress bar under the site header. Section headings are `display-2` with a mono number in `--b-subtle` |
| **Sign-in pages:** sign in, sign up, reset, invitation | Built (`AccountPage.vue`). One centred card (max 420 px) on `--b-surface`: the logo above it, a `display-3` heading, the fields, one brand button, and the way to the other page below. Errors appear under the field they concern, in `--st-danger` text with an icon. The setup of an authenticator app and the recovery codes use the same card |
| **Dashboard, profile, review** | The site header, then a `display-3` page title with the page's one main button. Built; no kicker, as the title says where one is. On the review and series pages the state and its buttons stay in sight under the header. Lists as bordered rows (`--b-border` dividers); statuses as lowercase mono chips (`draft`, `in review`, `published`) |
| **Builder** | Built. Neutral chrome so the canvas stands out: `--b-card` toolbars and drawers with `--b-border` edges, `body-sm` labels, `kicker` group headings in the list of components. Only Save is filled with the brand colour. The settings of a block use one set of controls (`components/builder/inspector.css` and `panels/parts/`): a small label over each field, one bar for a choice of a few, and a switch at the end of its line. The canvas shows the tutorial exactly as readers will see it, in the chosen mode and breakpoint |
| **Admin** | Built. `AdminLayout`: a 220 px sidebar from 1280 px, a 64 px rail of icons from 960 px, and a menu under the top bar below that; the page's title with its one primary button at the top right, which stay in sight. Tables are `DataTable`: `kicker` column headings, `body-sm` cells, and on a phone each row as a block. Figures in one bordered row (`StatRow`), forms in `AdminDialog`, states as a dot with a word (`StatusDot`) |
| **Notifications, toasts, dialogs** | Floating, with shadow (section 3.6). Toasts are short, sentence case, at most one action |
| **Page not found, no access** (APD F-3) | The site header, a kicker (`404` or `no access`), a `display-3` sentence, and the next steps as buttons |

## 7. Blocks

### 7.1 What authors may change, and what stays global

Authors may restyle a block freely (PRD BLD-4), but the theme comes first and every result is checked (DD-6).

**Stays global** (set by the site theme or by this brief, not per block):

- the neutral palette and the status colours, and what each status means;
- focus rings, motion and reduced motion;
- the reading-width cap;
- the fonts offered (the curated list);
- the interface around blocks (headers of code blocks and live-data blocks follow Mainline);
- the dark-mode rules.

**Authors may change, per block:**

- **The Container tab,** for any block. Its `style` holds 44 CSS properties: background, border, radius, padding, margin, size, font, colour and flex layout ([Data Schema](DATA_SCHEMA.md), block catalogue).
- **The Component tab:** the block's own settings (its `props`).
- **For titles and subtitles:** the text configuration (section 7.2).

**Colours (DD-6, DD-8):**

- Every colour picker (`ColorAlphaPicker`) shows the theme's colours first: brand, ink, ink-2, muted, card, surface, surface-2, border and the four status colours.
- A theme colour is stored as a **reference**, `token:<name>` (for example `token:brand`), not as hex. It follows later theme changes, and both modes, by itself. Today every colour is stored as hex (DES-10).
- A free colour is still allowed. It is stored as hex with an optional dark value, `{ "light": "#fff8dc", "dark": "#3a3420" }`. Without a dark value, one is derived (section 4).
- Saved page trees keep working: a plain hex string is read as a free colour with no dark value. The block-migration step (`utils/blockMigrations.ts`) leaves it as it is.

**Contrast checks (DD-6):**

- Every block that shows text is checked in both modes. That uses the existing helpers (`utils/wcagContrast.ts` and `utils/accessibilityChecks.ts`), which today run only in the title panel.
- The text colour is checked against the block's background, or for a hero against its overlay or background image.
- A failing block gets a warning badge in the builder and a line in a "Checks" list in the toolbar.
- Editors see the same list on the review page.
- The checks warn but never block saving or submitting.

### 7.2 Title and subtitle configuration

The [title and subtitle spec](../title-subtitle-config-spec.md) defines the settings for headings in the hero and other titled blocks (`TitleConfigPanel`, `types/blocks/textConfig.ts`). The settings are arranged in two layers:

- **Basic, always visible:** text, semantic tag (H1–H3, P, Span), text transform, maximum width, font, weight, size, line height, letter spacing, colour, alignment, margin, padding and width.
- **Advanced, collapsed:**
  - typography: style, word spacing, shadow, stroke and variable-font axes;
  - layout: position, z-index, overflow, minimum and maximum sizes;
  - appearance: background, border, radius, blend mode and opacity;
  - entrance and hover animation;
  - accessibility: ARIA label, role, contrast checker, SEO and "more than one H1" warnings.

Every size and spacing value can differ per breakpoint (Desktop, Tablet, Mobile). An unset value inherits from the next larger breakpoint.

This brief adds four rules:

- The **default** heading style is Mainline's: Inter Tight 600 with `-0.02em` tracking, sized from the type scale (H1 = `display-1`, H2 = `display-2`, H3 = `display-4`).
- **Colours** follow section 7.1: theme references first, and dark values.
- **Entrance and hover animations** are off under reduced motion.
- **Breakpoints** are those of section 9 (DC-10). Today the text configuration switches at 768 and 1,280 px, while the page grid stacks at 960 px (DES-11).

### 7.3 Default look of each block

The default look is what a block shows before the author changes anything. The [Data Schema](DATA_SCHEMA.md) lists every block's settings; ✗ marks block types the backend refuses to save today (PRD BLK-1).

| Block | Default look |
|---|---|
| `hero` | A full-width band: kicker badge, `display-1` title, `lead` subtitle, one brand button. Background `--b-card`. Authors may set a solid colour, gradient, image or video; over an image or video a dark overlay keeps the text above 4.5:1, which the check confirms |
| `section_heading` | `display-2`, with its number (`01`) in mono `--b-subtle` before it, and 40 px of space above |
| `heading`, `paragraph` | `display-2` to `display-4` by level; `body-lg` text in `--b-ink`, capped at 72 characters a line. Links in the brand colour, underlined |
| `callout`, `note` | A bordered box on `--b-card`, with a header strip holding a status dot and a mono label, then the body. A callout's strip has the status tint, a note's is neutral (`--b-surface`). The variant picks the status colour (`utils/calloutLook.ts`): note → info, tip → success, warning → warning, important → danger. No bar down one side unless the author asks for one |
| `button` | The Vuetify button with the brand colour by default; other variants: outlined (`--b-border-2`) and text |
| `image` | No border; optional caption in `body-sm` `--b-muted` below. `alt` is required unless the author marks the image decorative |
| `video` | 16:9, radius, black letterbox; captions on if the file has them; never autoplays with sound |
| `pdf_viewer`, `download` | Bordered card: a file-type kicker (`PDF · 2.4 MB`), the name as `title`, a download button |
| `carousel` ✗ | Slides with a 500 ms fade; arrows and dots as in the home banner; pause button; no auto-advance under reduced motion |
| `table`, `comparison_table` ✗ | `kicker` headings on `--b-surface-2`, `body-sm` cells, `--b-border` row lines, numbers right-aligned in tabular figures. The highlighted best value uses the success tint plus a "best" label, not colour alone |
| `code_block`, `annotated_code` ✗ | The prototype's dark panel: a header strip (dot, file name in mono, language chip, Copy), line numbers in `--code-muted`, `code` size. The panel's own colours are the `--code-*` tokens (`.code-dark`, `.code-light`), as an author may choose a light panel on a dark page and the other way round. Default theme `dark-plus`; the author may choose any of the 21 themes. Annotations use the status colours, with a numbered marker as well as colour |
| `serial_monitor` | A terminal panel in the code style, with a toolbar showing the baud rate in mono |
| `mermaid` | Drawn with Mermaid's `base` theme, its colours set from the tokens of the current mode, with Inter Tight labels |
| `math_equation` | KaTeX in `--b-ink`, centred when shown as a block |
| `html_embed`, `sim_*` | A bordered frame with a slim header strip (title, "open full screen"). Their content isn't themed (section 4) |
| `quiz` | A bordered card. Options are rows with a radio or checkbox. The selected option has a brand border and tint. After checking, correct and wrong answers are marked with an icon and the words "Correct" or "Not quite", in success or danger colours, never colour alone. The score is in `data` style |
| `poll` | Options as rows; results as brand-coloured bars with the percentage and count as text |
| `flashcard_deck` ✗ | A card that flips (a fade under reduced motion); progress in mono (`3 / 12`) |
| `image_hotspot` ✗ | Numbered pins in the brand colour with a white ring, keyboard-focusable; tooltip card on focus or click |
| `procedure` | Numbered steps on a vertical line; a done step shows a success tick and its number crossed out |
| `tabs`, `accordion` | Vuetify tabs with a brand underline; accordion rows with `--b-border` dividers and a chevron |
| `timeline` | A vertical line in `--b-border-2` with dots; dates in mono |
| `mqtt_chart`, `mqtt_value`, `mqtt_gauge`, `sensor_feed` | Section 8 |
| Planned: `parts_list` (D-9) | A bordered list: product name as `title`, SKU in mono, quantity, price (if shown) and stock as a status chip; a total row |

## 8. Data visualisation

**Decided (DD-10): Apache ECharts** for the live chart, the gauge and the value's sparkline.

- **Licence and cost:** Apache 2.0, free.
- **Today:** Apache ECharts, bundled and loaded only on pages with a chart, through `composables/useChart.ts` (PR #60).
- **Size:** ECharts is bundled with only the parts used (line, bar, gauge, the grid, tooltip, mark lines and the `aria` module), an estimated 300–400 KB. It is loaded only on pages that contain one of these blocks.

### 8.1 The live-data frame

All four live-data blocks share the frame from the prototype:

- **Header strip** (on `--b-surface-2`): a status dot with its state in words, then the topic and QoS in mono on the right: `● LIVE · 1.2 HZ` … `topic plant/b1/+ · qos 1`.
- **Body** on `--b-card`, with the block's content.
- **States**, each with a dot colour and words, never the dot alone (DC-14):

| State | Dot | Words | Value area |
|---|---|---|---|
| Connecting | Warning, steady (pulses only without reduced motion) | `connecting…` | Skeleton |
| Waiting for the first message | Success | `live · waiting for data` | `—` |
| Live | Success | `live`; the measured message rate (`live · 1.2 hz`) is still to come | The value |
| Stale: no message for 30 s | Warning | `stale · last 2 min ago` | The last value, in `--b-muted` |
| Disconnected or broker error | Danger | `disconnected` or `broker unavailable` | The last value, in `--b-muted` |
| Not set up (author view only) | None | `choose a broker and topic` | Placeholder |

### 8.2 Chart (`mqtt_chart`)

- **Type:** line (default), area or bar, over the last `windowSeconds` (default 60 s).
- **Series colour:** the brand colour. An area fill is the brand colour at 12% opacity.
- **Axes:**
  - labels in mono 11 px `--b-subtle`; the time axis as `HH:MM:SS`;
  - grid lines in `--b-border`; no axis box;
  - the y-axis label (`yLabel`) in `kicker` style above the axis.
- **Thresholds** are dashed mark lines in the colour the author picks (status colours offered first), each with its label as text at the line's end.
- **Tooltip:** a card with a border, the time in mono and the value in `title` style with its unit.
- **Updates** are not animated (`animation: false` for data). The chart keeps at most 2,000 points, dropping the oldest.
- **Renderer:** SVG, which is sharp at any zoom and in screenshots.
- **More than one series** (not offered yet) uses the palette below in order; each series is named in a legend and in the tooltip.

| Order | Light | Dark | Against card, light / dark |
|---|---|---|---|
| 1 | Brand (`--brand-primary`) | Brand (dark) | 4.81 / 5.35 |
| 2 | `#0072b2` | `#56b4e9` | 5.19 / 7.56 |
| 3 | `#c25400` | `#ff9a4d` | 4.60 / 8.29 |
| 4 | `#b4407f` | `#e58fc0` | 5.28 / 7.49 |
| 5 | `#7a5cc2` | `#a993ff` | 5.08 / 6.90 |
| 6 | `#8a6d00` | `#e6c84a` | 4.92 / 10.57 |

Colours 2–6 follow the Okabe–Ito palette's hues, which stay distinguishable for the common forms of colour blindness. They are darkened for light mode and lightened for dark, so each passes 3:1 against cards (in fact 4.5:1).

### 8.3 Gauge (`mqtt_gauge`)

- **Shape:** a 240° arc on `--b-surface-2`, filled with the brand colour from `min` to the value.
- **Colour zones:** if the author sets `colorLow`, `colorMid` and `colorHigh`, the fill takes the colour of the zone the value is in, and the zone's name is shown under the value ("high").
- **Value** in the `data` style at the centre, with its unit in mono `--b-muted`; `min` and `max` in mono `--b-subtle` at the ends of the arc.
- **No needle:** the arc is the needle.

### 8.4 Value (`mqtt_value`) and sensor feed

- **Value:** the cluster cell from the prototype:
  - a `kicker` label;
  - the value in the `data` style, with its unit in mono;
  - an optional brand-coloured range bar with `min` and `max` underneath;
  - an optional sparkline: a 32 px line of the last 60 s in the brand colour, with no axes.
  - A threshold the value has crossed colours the value and adds its label as text ("above 80 °C").
- **Sensor feed:** a table of the latest messages, with `kicker` column headings (TOPIC, VALUE, TIME) and values in mono. New rows appear at the top without animation.

### 8.5 Numbers, units and accessibility

- **Numbers:** `decimals` as the author sets them, tabular figures, the reader's locale for the decimal separator, and a space before the unit (`72.4 °C`, `108 L/min`).
- **Chart descriptions:**
  - Each chart has ECharts' `aria` description switched on.
  - A visible one-line summary under the chart gives the latest value, the minimum and maximum in the window, and any threshold crossed.
- **Announcements:** values are not announced as they change. Only a change of threshold state is announced, politely and at most once every 10 s, for example "Temperature above 80 °C".
- **Colour is never the only signal:** states, zones and thresholds always carry words.

## 9. Responsive design

**Breakpoints.** Vuetify's thresholds, set in `main.ts`, and Tailwind's breakpoints (reset in `styles/tailwind.css`) are the same:

| Name | From | Typical device | Layout |
|---|---|---|---|
| `xs` | 0 | Phone | One column; page side padding 16 px; display sizes step down |
| `sm` | 600 px | Large phone, small tablet | One column; side padding 20 px |
| `md` | 960 px | Tablet, small laptop | The tutorial grid's 12 columns apply; Vuetify's `mobile` flag turns off |
| `lg` | 1,280 px | Laptop, desktop | Content reaches its 1,280 px maximum |
| `xl` | 1,920 px | Large desktop | No change; the content stays centred |
| `xxl` | 2,560 px | Very large screens | No change |

- **Tutorial grid:** blocks keep their 12-column positions from 960 px up. Below that, every block takes the full width, in reading order (today's `col-span-12 md:col-span-n`).
- **Block breakpoints** (title and text settings, the builder's preview modes) use the same names (DC-10): Mobile below 600 px, Tablet 600–1,279 px, Desktop from 1,280 px.
- **Smallest width:** every page works at 360 px wide with no sideways scrolling, except inside code blocks and wide tables, which scroll on their own.
- **Touch targets** are at least 24 × 24 px with space around them; primary buttons and list rows are at least 40 px tall.
- **Builder:** needs a screen at least 960 px wide. Below that it shows "The builder needs a wider screen" with a link back to the dashboard (DC-9).
- **Admin:** works from 390 px; below 960 px its sidebar becomes a menu.

## 10. Accessibility

The target is **WCAG 2.1 AA** for every page (PRD PLT-3, TRD CMP-3).

| Area | Rule |
|---|---|
| Contrast | Text 4.5:1 (large text 3:1); control borders, focus rings, chart lines and status dots 3:1. Section 3.2 lists the passing pairs |
| Focus | Every interactive element shows a visible focus ring on keyboard focus: 2 px solid `--focus-ring` (the brand colour) with a 2 px offset, using `:focus-visible` (DC-13). `outline: none` is never used without a replacement. The ring is a global rule in `assets/main.css`, outside the CSS layers, so that no `outline-none` left on a control takes it away; a Vuetify field draws its own frame instead |
| Keyboard | Everything works without a mouse: menus, dialogs (focus trapped and returned), tabs, accordions, carousels, quiz options, hotspots, the builder's block list. Drag and drop in the builder has a keyboard alternative (move up, move down, change width) |
| Motion | Section 3.8: reduced motion respected; anything that moves on its own can be paused |
| Images and media | `alt` required unless marked decorative; videos with captions where the file has them; no sound without a press |
| Structure | One H1 per page; headings in order; landmarks (`header`, `nav`, `main`, `footer`); `lang="en"` on the page; link text that makes sense alone |
| Forms | A visible label for every field; errors next to the field, in text and colour, and announced; required fields marked in words |
| Live content | Section 8.5: summaries, polite announcements, words with every colour |
| Checks in the builder | Contrast on every text block (section 7.1). PRD BLD-11 adds missing alt text, heading order and more than one H1 to the same "Checks" list |
| Testing | Automated axe checks on the key pages in the Playwright suite (TRD TST-1), in both modes and at 360 and 1,280 px; a manual keyboard and screen-reader pass before each release that changes a screen |

## 11. Voice and tone

### 11.1 Who we speak to

Public readers (hobbyists, makers, students and hardware customers who arrive from search), and the authors, editors and admins who run TechLearn (DD-1). TechLearn speaks like a **senior engineer explaining something to a colleague**: precise, plain and friendly, without hype.

### 11.2 Rules for interface text

| Rule | Write | Not |
|---|---|---|
| Sentence case for headings, buttons and labels | Submit for review | Submit For Review |
| Buttons start with a verb and say what happens | Start tutorial · Save · Send code | OK · Submit · Click here |
| Mono kickers: short, uppercase, joined by " · " | `IOT · INTERMEDIATE · 22 MIN` | Long sentences in capitals |
| System values in mono, lowercase, as they are | `esp32-temperature-logger` · `TL-MCU-001` · `plant/b1/+` · `in review` | Quoted or title-cased |
| Real figures only; `—` while loading | 1,284 readers this week | "99.98% uptime" when nothing measures it |
| Errors say what happened and what to do next | That code has expired. Send a new one. | Error 410 · Something went wrong |
| Empty states say what will appear and how to add it | No tutorials yet. Start one from the dashboard. | No data |
| Dates: ISO in metadata, relative for live data | `updated 2026-12-16` · `last value 2 min ago` | 12/16/26 |
| No emoji, no exclamation marks, no "simply" or "just" | Your account is ready. | Woohoo! You're all set 🎉 |
| British English, as in these documents (DC-15) | colour · organisation · licence (noun) | Mixed spellings, as today (DES-16) |

### 11.3 Words to use

| Use | For | Not |
|---|---|---|
| sign in, sign out, sign up | The actions and their buttons | log in, login, logout, register (all in use today, DES-16) |
| tutorial | One published piece | course, lesson, article |
| track | A group of tutorials on one subject | category (in the interface) |
| block | One element of a tutorial page | component, widget (in the interface) |
| broker, topic | MQTT, as engineers say it | channel, feed |
| submit for review, request changes, approve, publish | The workflow (PRD section 6) | send, reject |
| learner | Someone reading or taking quizzes | student or viewer, which are role names |

### 11.4 E-mails

TechLearn sends these e-mails through notif-svc: the sign-up code, the password-reset code, the invitation, and notices about the account.

**As built:**

- Plain HTML with near-black buttons (`#111827`), no logo and no brand colour.
- A plain-text part is included, which is good.
- The code e-mails' last line says "TechLearn" even where `MAIL_FROM_NAME` sets another name.
- The invitation shows the raw role ("student").

These are DES-14.

**Decided (DD-7, DC-17):** one Mainline template for all of them.

- **Layout:**
  - Light only, with `color-scheme: light`.
  - A 560 px card on `#f8f9fb`, built with tables so that every e-mail client lays it out the same way.
  - The system font stack, because web fonts are unreliable in e-mail clients.
- **Logo:** the wordmark as text: the brand-coloured square and `techlearn` in mono.
- **Buttons:** in the light brand colour, read from the settings document when the e-mail is sent, with white text (at least 4.5:1, guaranteed by DD-2).
- **Codes:** 32 px mono, letter-spaced, in a bordered box, so they are easy to read and copy.
- **Footer:** one line on why the e-mail was sent and what to do if it was unexpected, plus the site's address.
- **Privacy:** no images that load from the web, no tracking pixels, no link tracking.
- The plain-text part is kept, and is written so that it reads well on its own.

| E-mail | Subject | First line | Notes |
|---|---|---|---|
| Sign-up code | Your TechLearn sign-up code | Enter this code to finish creating your account. | The code; "It expires in 5 minutes." |
| Password-reset code | Your TechLearn password-reset code | Enter this code to choose a new password. | The code; "It expires in 15 minutes." Ignore line |
| Welcome | Welcome to TechLearn | Your account is ready. | Sign-in button; the e-mail address to sign in with, not a username |
| Invitation | You're invited to TechLearn | An administrator has invited you to join TechLearn as an author. | The role in words ("an author", "a learner"); button "Set your password"; "The link works once and expires in 7 days." |

The product name in every subject and line is `MAIL_FROM_NAME`, which defaults to TechLearn.

## 12. Findings

Found while writing this brief, against `07cb12e`. Severity: **High** misleads people or breaks the product's look for everyone; **Medium** breaks accessibility, licensing or the theme for many screens; **Low** is inconsistent with a small effect. **Probable** means read from the code, not seen in a browser.

| ID | Severity | Status | Finding | Effect | Suggested fix |
|---|---|---|---|---|---|
| DES-1 | Medium | Built (DD-2), the builder last on 2026-12-25: `--b-subtle`, the defaults, the presets and the Theme page's check are in place, and no text uses `--b-faint` any more | Contrast below AA: white on the default brand green is 4.33:1, the green as text on the page 4.11:1. Three of the other four presets fail (blue 3.68, terracotta 4.14, purple 4.23). `--b-faint` (2.6:1) is used for text in 114 places. The Theme page accepts any colour | Buttons, links and small labels are hard to read for people with low vision; PLT-3 can't be met | New defaults and presets (section 3.2), `--b-subtle` for quiet text, the Theme page refuses failing colours |
| DES-2 | Medium | Built (DD-3) | The Theme page's radius and font don't take effect: `stores/theme.ts` and the page write `--border-radius` and `--font-family`, but Mainline reads `--brand-radius` and `--brand-font`. The font list offers Source Serif 4 and JetBrains Mono as the site font | Admins change settings that do nothing | Write the source tokens (section 3.1); sans-serif fonts only |
| DES-3 | Medium | Built (DC-12). Dark mode itself is section 4 | Fixed 2026-12-21: the light theme's brand and status colours come from the tokens, and the viewer's blocks show them. Fixed 2026-12-22: Vuetify's theme colour classes are on, so `color="primary"` and the other theme names in the builder, admin and account pages show the theme's colour, and the few palette names there became tokens. Open: there is no dark theme, and Vuetify buttons are pill-shaped, whatever the brand radius is | Two accent colours and two shapes across the app | Register light and dark Vuetify themes from the tokens and TechLearn's own defaults (section 5.3) |
| DES-4 | Medium | Built (DD-1): home page, header, footer, admin sidebar, shop and Theme page since 2026-12-20 | Public pages speak as an internal tool and show made-up figures: "internal · engineering library · since 2023", "at internal cost"; "UPTIME 99.98% · broker · 46d 12h"; footer "STATUS · operational", "uptime 99.98%", "© 2025 techlearn · self-hosted · single-org · build a3f7c12 · last sync 4m"; "v3.2.0" in the nav, footer and admin sidebar. The Theme page shows "broadcast 248", increased by a random number at each save | Public readers are misled, and the figures never change | Public copy; real figures or none |
| DES-5 | Medium | Built (DD-4): the interface and tutorial fonts come from TechLearn itself, a tutorial font only where it is used (#51), and there is one icon set, Material Symbols, from the app's own files (P2-2). The interface asks no other site for a font or an icon; `src/test/icons.spec.ts` keeps it so | Every page loads 62 font families from Google Fonts (`index.html`, `assets/main.css`), and icons are fetched one by one from Iconify's public API, because the bundled Material Symbols set is installed but never registered. Icons come from four systems | Readers' IP addresses go to Google and Iconify; slow first load; icons missing if those services are blocked | Self-host fonts, bundle icons, one icon set (sections 3.4, 3.7). The scripts from CDNs are TAD RISK-31 |
| DES-6 | Medium | Fixed on `main` ([PR #60](https://github.com/tajay59/techlearn/pull/60), 2026-12-18); closes when deployed | The MQTT chart and gauge use Highcharts, and the value's sparkline ApexCharts, both loaded from CDNs, ApexCharts with no version. Highcharts needs a paid licence for commercial use, and TechLearn has a shop. The TAD and TRD say Highcharts isn't used. If the CDN is blocked, the block says "Highcharts not loaded" | A licence breach, and charts that depend on another company's servers | Apache ECharts, bundled (section 8). The TAD's owner should correct its stack row ("own charts") |
| DES-7 | Medium | Built 2026-12-24: one global ring, which no class can take away | Keyboard focus is hidden in places: `outline-none` appears on 57 lines, 40 of them with no ring instead, and no style uses `:focus-visible` | Keyboard users lose track of where they are (WCAG 2.4.7) | The focus ring of section 10, applied globally; remove bare `outline-none` |
| DES-8 | Medium | Partly built: the home and Learn carousels since 2026-12-20 | Nothing respects reduced motion (no `prefers-reduced-motion` anywhere). The home banner advances every 6.5 s and pauses only while a mouse is over it | People sensitive to motion can't stop it; keyboard and touch users can't pause it (WCAG 2.2.2) | Section 3.8: a pause button, no auto-advance under reduced motion |
| DES-9 | Medium | Built 2026-12-25 (DD-7): every screen takes its colours from the tokens, and `src/test/colours.spec.ts` keeps it so | 3,805 classes used Tailwind's stock colours (`text-gray-400`, `text-blue-500`, …) instead of the tokens: the tutorial page, builder, admin, dashboard and sign-in pages | Those screens look like another product and can't follow dark mode | Move each screen to tokens when it is next changed; no new stock colours |
| DES-10 | Medium | Decided (DD-6, DD-8) | Block colours are stored as plain hex with no dark value, and contrast is checked only in the title panel | A brand change doesn't reach authors' colours; unreadable blocks in dark mode; poor contrast goes unnoticed | Theme references, dark values, checks on every text block (section 7.1) |
| DES-11 | Low | Default (DC-10) | Breakpoints disagree: text settings switch at 768 and 1,280 px, the tutorial grid stacks at 960 px, Vuetify and Tailwind use 600, 960 and 1,280 px | Between 768 and 959 px, headings use tablet sizes in a phone layout | One set of breakpoints (section 9) |
| DES-12 | Low | Built 2026-12-24: the blocks take every colour from the tokens; what authors stored stays | Blocks hard-code colours and refer to tokens that don't exist: 28 hex codes in the MQTT viewers, the callout's pastel palette, `var(--color-border, …)` (never defined). Older copies of the MQTT viewers (`components/viewer/ViewerMqtt*.vue`) are no longer used | Blocks ignore the theme and dark mode | Use the tokens; delete the unused copies |
| DES-13 | Low | Built (P2-2, DD-4): the curated list; the builder flags a font no longer offered | The author font picker offers 65 fonts, including novelty scripts (Alex Brush, Great Vibes, UnifrakturCook, Jim Nightshade, Pirata One, MedievalSharp) | Hard-to-read tutorials; every font downloaded on every page | The curated list (section 3.5) |
| DES-14 | Low | Open | E-mails are unbranded; the code e-mails' footer says "TechLearn" regardless of `MAIL_FROM_NAME`; the invitation shows the raw role ("student") | Inconsistent and slightly confusing e-mails | The template and texts of section 11.4 |
| DES-15 | Low | Fixed 2026-12-20: real OKLCH values | The Theme page labels a colour readout "oklch", but computes it with a rough approximation: L is luminance, and C and H are not OKLCH values | Admins see wrong colour values | Compute OKLCH properly, or show hex and the contrast ratios instead |
| DES-16 | Low | Open | Interface wording is mixed: "Login" and "Sign in", "Logout", "Register" and "Sign up"; "colour" and "color" in labels | Small inconsistencies | The word list and spelling of section 11 |
| DES-17 | Medium | Fixed 2026-12-25, the builder last. Found 2026-12-22 by axe in the browser tests | Controls without a name or with the wrong role: icon buttons (show password, the builder's back arrow, the PDF viewer's page buttons), the logo's link on the sign-in pages and the Dashboard, the eight boxes of an e-mailed code, the progress bars of quizzes and procedures, and the lists of the builder's components and the admin sidebar, whose items have another role than their list. The captions in the builder's settings aren't tied to their boxes. On a phone, a table wider than the screen can't be scrolled with the keyboard | A screen reader says "button" or "link" and no more (WCAG 1.3.1, 4.1.2) | An `aria-label` on each; `<label for>` in the settings; a plain list for the components |
| DES-18 | Low | Open. Found 2026-12-22 by axe | A tutorial card's link is named by its title alone, but shows its track, length and difficulty too | Someone using voice control who reads out another part of the card gets nothing (WCAG 2.5.3) | Drop the link's `aria-label`, or put the visible text in it |
| DES-19 | Medium | Fixed 2026-12-23: below 1,536 px the modes are icons, below 1,700 px the fonts aren't named, and the title is shortened first. Found 2026-12-22 by the browser tests; it reached 1,440 px too | The builder's top bar is wider than a 1,280 px window: "Submit for Review" is cut off, and the whole page scrolls sideways when a button near its end is reached | On a common laptop the author doesn't see the whole of the button that ends their work | Let the bar shrink: icons without words, or a menu for the lesser actions, below 1,440 px |

## 13. Decisions and defaults

### 13.1 Decisions

Made by the product owner on 2026-12-16 while this brief was written.

| ID | Question | Decision |
|---|---|---|
| DD-1 | Whose voice, and which figures? | Mainline's look with a voice for public readers: no "internal" or "single-org" copy. Only real figures (release version, build, measured status) or none; made-up numbers removed |
| DD-2 | How is colour contrast guaranteed? | AA defaults: brand green `#1b8254`, presets adjusted to pass, quiet text moved to `#6b7380` (`--b-subtle`), today's faint grey kept for decoration only. The Theme page refuses a brand colour that fails 4.5:1 and suggests the nearest passing shade |
| DD-3 | What does the site theme control? | The brand colour, the corner radius and the site font, chosen from a short list of sans-serif fonts that suit Mainline. The neutral greys and the display and mono fonts are fixed. Radius and font are wired to the Mainline tokens so they apply. Serif fonts are for tutorial content only |
| DD-4 | Where do fonts and icons come from? | Self-hosted: the three Mainline fonts and a curated list of tutorial fonts, a tutorial font loaded only where it is used. Icons from the bundled Material Symbols set; the MDI font and PrimeIcons go; scripts bundled. All free (SIL OFL, Apache 2.0 or the Ubuntu Font Licence); nothing to pay |
| DD-5 | Is there a dark mode? | Yes, from the first release. It follows the device's setting, and can be switched |
| DD-6 | How much may authors restyle a block? | Freely, theme first, and checked: colour pickers offer the theme's colours first and store them as references, so they follow theme changes; other colours stay allowed. Every block with text gets a contrast check that warns the author and is shown to the editor in review, without blocking |
| DD-7 | Which screens does Mainline cover? | Every screen and e-mail. Existing screens move over when they are next changed; new work must use the tokens |
| DD-8 | What happens to authors' free colours in dark mode? | Each may have a dark value set by the author; without one, the app derives it (same hue, lightness adjusted to pass AA). The builder has a dark preview, and the contrast check runs in both modes |
| DD-9 | How is the dark-mode brand colour set? | Derived from the light one by the Theme page, shown beside it, and replaceable by the admin. The refusal rule applies to both |
| DD-10 | Which library draws the live-data charts? | Apache ECharts for the chart, the gauge and the sparkline: one library under Apache 2.0, free, with dark theming and accessibility helpers; an estimated 300–400 KB, bundled. It replaces Highcharts and ApexCharts |
| DD-11 | What is the colour palette? | Chosen on 2026-12-20: navy `#133250` leads (main buttons, links, current items), sky `#80b5d7` for highlights and selected fills, blue-grey `#bcc7d9` for stronger borders, mauve `#e6dfe4` for one featured panel per screen, and light grey `#ededed` for chips and header strips. The page background and text colours stay. This replaces the green default of DD-2. [DESIGN.md](../DESIGN.md) describes the result |

### 13.2 Defaults chosen while writing

| ID | Default |
|---|---|
| DC-1 | The brief describes the design as decided; the code's current state is given where it differs, with a finding |
| DC-2 | Token names keep today's families (`--b-*`, `--brand-*`, 459 Tailwind uses). New: `--b-subtle`, `--brand-light`, `--brand-dark`, `--brand-on`, `--focus-ring`, `--st-*`. The older aliases (`--surface`, `--text-primary`, `--border-radius`, …) stay as aliases until no code uses them |
| DC-3 | The dark palette of section 3.2, and the derivation rule for the dark brand colour (5:1 target, default `#22a268`) |
| DC-4 | The mode switch offers System, Light and Dark, in the site header and the account menu. The choice is kept in the browser, and in the account's preferences for signed-in people. It is applied before the app mounts |
| DC-5 | The type scale of section 3.4, from the handoff and the tutorial prototype; nothing below 11 px |
| DC-6 | Text blocks cap their lines at 72 characters; code, tables, charts and images can use the full block width |
| DC-7 | The curated tutorial font list of section 3.5 |
| DC-8 | Icons: Material Symbols through `AppIcon`, bundled; 16, 20 and 24 px |
| DC-9 | The builder needs at least 960 px of width; below that it says so |
| DC-10 | One set of breakpoints: Mobile below 600 px, Tablet 600–1,279 px, Desktop from 1,280 px for block settings; the grid stacks below 960 px |
| DC-11 | The motion durations and reduced-motion rules of section 3.8 |
| DC-12 | Vuetify gets light and dark themes from the tokens, and TechLearn's own component defaults instead of the `md3` blueprint's shapes |
| DC-13 | The focus ring: 2 px solid `--focus-ring` with a 2 px offset, on `:focus-visible` |
| DC-14 | Live-data blocks share one frame and state model; data is stale after 30 s without a message |
| DC-15 | Interface text is in British English, like these documents |
| DC-16 | The four status colours of section 3.2, and the mapping of callout variants onto them |
| DC-17 | One light-only e-mail template with the brand colour from the settings document, no remote images and no tracking |

## 14. Coverage of the index's requirements

| The documentation index asks for | Where |
|---|---|
| Direction "B · Mainline" (technical editorial), from the handoff and the prototypes in `designpages/` | Section 2 |
| Design tokens: the admin theme in settings-svc, injected by `stores/theme.ts` as CSS custom properties | Sections 3.1–3.3 |
| Light and dark (`.dark`) | Section 4, colours in 3.2 |
| Typography and the font-pairing system (settings-svc font pairings, `FontPairingExplorer`) | Sections 3.4 and 3.5 |
| Spacing, radius, elevation | Section 3.6 |
| How Vuetify and Tailwind are combined (the layer order in `src/styles/layers.css`), and which to use for new components (TRD DEP-4) | Section 5 |
| Blocks: the default look of each type; what authors may change per block (`style`, text configuration) and what stays global; the title and subtitle configuration | Section 7 |
| Data visualisation: MQTT chart, gauge and value blocks | Section 8 |
| Responsive breakpoints (Vuetify thresholds in `main.ts`) | Section 9 |
| Accessibility (WCAG 2.1 AA; `utils/wcagContrast.ts`, `utils/accessibilityChecks.ts`) | Section 10, and checks in 7.1 |
| Tone of voice for the interface and e-mails (OTP, invitation) | Section 11 |
