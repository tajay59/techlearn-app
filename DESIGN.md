---
name: TechLearn
description: An engineering notebook for free, hands-on tutorials, calm, dense and precise.
colors:
  navy: "#133250"
  on-navy: "#ffffff"
  sky: "#80b5d7"
  mauve: "#e6dfe4"
  blue-grey: "#bcc7d9"
  light-grey: "#ededed"
  surface: "#f8f9fb"
  card: "#ffffff"
  ink: "#0e1116"
  ink-2: "#2b323d"
  muted: "#5b6573"
  faint: "#9aa1ac"
  border: "#e4e7ed"
typography:
  display:
    fontFamily: "Inter Tight, Geist, system-ui, sans-serif"
    fontSize: "52px"
    fontWeight: 600
    lineHeight: 1.04
    letterSpacing: "-0.02em"
    fontFeature: "'ss01', 'cv11'"
  headline:
    fontFamily: "Inter Tight, Geist, system-ui, sans-serif"
    fontSize: "28px"
    fontWeight: 600
    lineHeight: 1.5
    letterSpacing: "-0.02em"
    fontFeature: "'ss01', 'cv11'"
  title:
    fontFamily: "Inter Tight, Geist, system-ui, sans-serif"
    fontSize: "14.5px"
    fontWeight: 600
    lineHeight: 1.375
    letterSpacing: "-0.02em"
    fontFeature: "'ss01', 'cv11'"
  data:
    fontFamily: "Inter Tight, Geist, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "'ss01', 'cv11'"
  lead:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  body:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
  body-sm:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.625
  action:
    fontFamily: "Geist, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 600
    lineHeight: 1.5
  label:
    fontFamily: "JetBrains Mono, ui-monospace, monospace"
    fontSize: "11px"
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: "0.06em"
rounded:
  sm: "4px"
  brand: "6px"
  lg: "8px"
  xl: "12px"
  full: "9999px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "20px"
  gutter: "28px"
  xl: "40px"
  xxl: "64px"
components:
  button-primary:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.on-navy}"
    typography: "{typography.action}"
    rounded: "{rounded.brand}"
    padding: "10px 18px"
    height: "40px"
  button-secondary:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.action}"
    rounded: "{rounded.brand}"
    padding: "10px 18px"
    height: "42px"
  button-secondary-hover:
    backgroundColor: "{colors.surface}"
  filter-pill:
    backgroundColor: "{colors.card}"
    textColor: "{colors.muted}"
    rounded: "{rounded.full}"
    padding: "6px 12px"
    height: "32px"
  filter-pill-active:
    backgroundColor: "{colors.navy}"
    textColor: "{colors.on-navy}"
    rounded: "{rounded.full}"
    padding: "6px 12px"
    height: "32px"
  tag:
    backgroundColor: "{colors.light-grey}"
    textColor: "{colors.muted}"
    rounded: "{rounded.sm}"
    padding: "1px 6px"
  card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.brand}"
    padding: "12px"
  panel-featured:
    backgroundColor: "{colors.mauve}"
    textColor: "{colors.ink}"
    rounded: "{rounded.brand}"
    padding: "32px"
  nav-link:
    textColor: "{colors.muted}"
    rounded: "{rounded.brand}"
    padding: "6px 10px"
  nav-link-active:
    textColor: "{colors.navy}"
    rounded: "{rounded.brand}"
    padding: "6px 10px"
  input:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.xl}"
    padding: "14px 16px"
    height: "51px"
---

# Design System: TechLearn

## Overview

**Creative North Star: "The Engineering Notebook"**

TechLearn looks like a well-kept engineering notebook: ruled, dense and calm, with the numbers where you expect them. Pages are built from full-width bands of white and cool off-white, each closed by a thin line. Headings are tight and plain. Anything that is data or metadata is set in mono, so a reader can tell a part number, a topic or a duration from prose at a glance.

Colour is quiet and cool. Deep navy does the work of ink and action, sky marks the passage worth noticing, and pale mauve sets a featured panel apart from the ruled page. The rest stays neutral, so code, diagrams and live readings are the most vivid things on a tutorial page.

**Status of this file.** The colour palette was chosen on 2026-12-20 and is in the design tokens, the home page, the Learn page and the shop. The admin, builder, tutorial and sign-in pages still carry some older greys and blues. A site whose settings already store a brand colour keeps it until an admin picks navy on the Theme page. Type, spacing, shapes and component structure were measured from the running code the same day. `docs/DESIGN_BRIEF.md` holds changes that are decided but not built.

**Key Characteristics:**
- Full-width bands closed by thin lines, not floating sections
- One dark action colour, navy
- Plain, tight headings with mono facts beside or below them, never a label above
- Flat at rest, with borders doing the work of shadows
- Dense cards with small corners

## Colors

A cool, ink-led palette: one deep navy, one clear sky, and three pale tints that sit quietly beside white.

### Primary
- **Drafting Navy** (#133250): main buttons, links, the active navigation item and the selected filter. White on it is 13.1:1.

### Secondary
- **Blueprint Sky** (#80b5d7): highlight and selected fills, with navy or ink text on top (navy on it is 5.9:1). It is a fill, never a text colour: on white it is only 2.2:1.

### Tertiary
- **Margin Mauve** (#e6dfe4): the background of a featured panel. Use it once on a screen, so it keeps its meaning.

### Neutral
- **Ruled Blue-Grey** (#bcc7d9): stronger borders and the hover border on cards.
- **Tab Grey** (#ededed): chips, tags, header strips and loading placeholders.
- **Notebook Page** (#f8f9fb): the page background and alternate bands.
- **Card White** (#ffffff): cards, the site header and the other bands.
- **Ink** (#0e1116): headings and body text.
- **Soft Ink** (#2b323d): secondary text and footer links.
- **Pencil** (#5b6573): descriptions, labels and metadata. It passes on mauve only just (4.51:1) and fails on blue-grey and sky.
- **Quiet Pencil** (#6b7380): the quietest text: captions, dates, counts. 4.5:1 on the page, so not on tab grey.
- **Faint Pencil** (#9aa1ac): decoration only, never text. It is 2.5:1 on the page.
- **Hairline** (#e4e7ed): default borders and dividers.

### Named Rules
**The Navy Speaks Rule.** If it can be clicked as the main action, or it is the current item, it is navy. Nothing else on the page competes with it.

**The Sky Is a Highlighter Rule.** Sky goes behind words, never into them. Text on sky is navy or ink.

**The Not By Colour Alone Rule.** Sky and blue-grey are too light against white to mark a state by themselves. Pair them with a label, an icon or a darker edge.

## Typography

**Display Font:** Inter Tight (with Geist, system-ui)
**Body Font:** Geist (with system-ui)
**Label/Mono Font:** JetBrains Mono (with ui-monospace)

**Character:** Tight, plain headings over a neutral reading face, with mono carrying everything a machine would recognise.

### Hierarchy
- **Display** (600, 52px, 1.04): the home page hero, at most 720px wide. It is 44px from 600px to 959px and 36px below 600px.
- **Headline** (600, 28px, 1.5): section headings. The hardware section uses 24px and banners 30px.
- **Title** (600, 16px, 1.375): card titles, limited to two lines. Track titles are 19px.
- **Data** (600, 26px, 1): figures in the stats bar and reading panels, with the unit beside them in 11px mono.
- **Lead** (400, 16px, 1.55): the paragraph under a hero heading, at most 560px wide.
- **Body** (400, 14px, 1.55): interface text and section descriptions.
- **Body small** (400, 13px, 1.625): card descriptions, limited to two lines.
- **Action** (600, 13.5px, 1.5): button labels.
- **Label** (400, 11px mono): tags, minutes, dates, counts and part numbers. 11px is the smallest text on public pages. A label never sits above a heading: the heading speaks for itself.

### Named Rules
**The Mono Means Data Rule.** Part numbers, topics, slugs, units, dates and counts are mono. Sentences never are.

**The No Serif Rule.** The interface has no serif type. Serif belongs only to fonts an author picks inside a tutorial.

## Layout

Each section is a full-width band holding content at most 1280px wide, with 28px side padding. Bands alternate between card white and the notebook page, closed by a hairline, with 36px to 64px of padding above.

A section opens with its headline, sometimes a one-line description under it, and often an underlined link such as "Browse all tutorials →" at the far right. Cards sit in four columns for tutorials and hardware, and three for tracks, with 10px to 16px between them.

The home page uses the shared breakpoints: card grids have one column below 600px, two from 600px, and four (three for tracks) from 960px; the hero puts the library panel beside the text from 1025px. The design system's shared breakpoints are 600, 960, 1280, 1920 and 2560px. Below 960px the site header folds its links into a menu.

## Elevation & Depth

The system is flat. Depth comes from the white and off-white bands and from 1px borders. On the home page, a card gains a small shadow only while the pointer is over it.

### Shadow Vocabulary
- **Card hover** (`box-shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1)`): appears with the stronger border when a card is hovered.
- **Field focus** (`box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.15)`): the ring on sign-in fields today. Its blue is not in this palette.

### Named Rules
**The Flat at Rest Rule.** Nothing on the page has a shadow until someone points at it.

## Shapes

Corners are small and consistent on public pages: 6px for buttons, cards, banners and panels, set by one brand radius. Tags use 4px. Filter pills and status dots are fully round. The header's search box and small page buttons use 8px, and sign-in fields and buttons 12px.

The builder and admin pages mostly use 8px and 12px corners, which belong to an older style. New public screens use 6px.

Every container has a 1px border. Product and banner spaces without a picture show a fine diagonal hatch, like the shaded part of a technical drawing.

## Components

Components are plain and precise: a thin edge, small corners and no decoration that does not carry information.

### Buttons
- **Shape:** small corners (6px)
- **Primary:** navy with white text, 10px 18px padding, 40px tall, often with a 13px arrow after the label
- **Hover / Focus:** the primary button has no hover change today, and focus uses the browser's default ring
- **Secondary:** white with ink text and a hairline border; the background changes to notebook page on hover

### Chips
- **Filter pills:** fully round, 32px tall, 12px medium text, each with its count in a smaller nested pill
- **State:** unselected is white with a hairline; selected is solid navy with white text
- **Tags:** tab grey, 4px corners, 10px mono text

### Cards / Containers
- **Corner Style:** small (6px), with contents clipped to the corner
- **Background:** card white, or notebook page when the card sits on a white band
- **Shadow Strategy:** none at rest; see Elevation & Depth
- **Border:** 1px hairline, changing to blue-grey on hover over 150ms
- **Internal Padding:** 12px on tutorial and hardware cards and 18px on track cards

### Inputs / Fields
- **Style:** 1px grey border, 12px corners, 14px text, 51px tall on sign-in pages
- **Focus:** the border changes colour and a soft 3px ring appears
- **Search:** the header's search is a small mono button, 8px corners, that opens a full-width field below the header

### Navigation
- **Header:** a 48px white bar that stays at the top, closed by a hairline
- **Links:** 13px in pencil; hover adds a pale grey background; the current page is semibold with no background
- **Account:** from 960px, "Sign in" as a white button with a hairline border and "Sign up" in navy, both in words; signed in, "Dashboard" and an icon button to sign out
- **Below 960px:** the logo, a search button and a menu button, each 44px. The menu opens under the header as a list of links, with the account buttons last; Escape closes it

### Reading Panel
The signature component. A bordered panel with a white header strip holding a mono name, then a two-column grid of cells divided by hairlines. Each cell has a large figure with a short label under it. The home page shows the library's own counts in it. Show real readings, never invented ones; add a status dot and a topic only for data that is live.

### Tutorial Card
A bordered card with no picture: the title (two lines at most), a two-line summary, then a hairline and two lines of mono facts: the track as a tab-grey tag with, for new tutorials, the date at the right; then minutes and difficulty. Neither line wraps, so every card's footer has the same height; a long track name is cut short. The title underlines while the pointer is over the card. One component (`TutorialCard.vue`) serves every list on the home page and the Learn page.

### Banner
A band on the grey page colour at the top of the home page, opened by a plain "Featured" label and a mono counter. Inside it, a bordered card at least 440px tall, with a picture on the left and a 460px text column on the right. The card itself is the mauve featured panel. The column holds the title, the description, one mono line of facts taken from the tutorial or product it names, and a white secondary button with a hairline border: "Read the tutorial", "See it in the shop" or "Browse the tutorials". The page's one navy button stays in the hero below. Below the card are previous, pause and next buttons and one tab per slide, named by kind and title; the current tab is filled with sky. Slides fade over 450ms and change every 6.5 seconds. A slide whose tutorial isn't published or whose part isn't in the shop is not shown, and with none left the band is hidden.

## Do's and Don'ts

### Do:
- **Do** use navy for the main action and the current item, and for nothing decorative.
- **Do** put navy or ink text on sky, mauve, blue-grey and tab grey.
- **Do** set part numbers, topics, units and dates in JetBrains Mono.
- **Do** close each band with a 1px hairline.
- **Do** use 6px corners on new public screens.
- **Do** check every text pair against WCAG AA, 4.5:1 for normal text.

### Don't:
- **Don't** use sky or blue-grey as a text colour, or as the only sign of a state.
- **Don't** put new text in faint pencil (#9aa1ac). It fails AA on every light background here.
- **Don't** place pencil text on blue-grey or sky. Use navy or ink.
- **Don't** add shadows to things at rest.
- **Don't** use serif type in the interface.
- **Don't** show placeholder figures as if they were real.
