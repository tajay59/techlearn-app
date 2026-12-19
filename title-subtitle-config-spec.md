# Feature Specification: Layered Configuration System for Title & Subtitle Components

## Goal

Redesign the **Title** and **Subtitle** configuration panels to:

1. Keep common settings immediately accessible for most users.
2. Hide advanced settings behind collapsible sections.
3. Support responsive controls (Desktop / Tablet / Mobile).
4. Organize configuration into logical groups.
5. Maintain scalability for future text components.

Target UX inspiration:

- Webflow
- Framer
- Elementor
- Shopify Theme Editor

Principle:

> Beginner users should edit text, size, color, and alignment quickly.  
> Advanced users should be able to configure semantic tags, responsive typography, animation, accessibility, shadows, transforms, and positioning without cluttering the UI.

---

# 1. Separate Basic vs Advanced Configurations

Every configuration group supports:

```ts
type ConfigSection = {
  title: string
  collapsed: boolean
  mode: "basic" | "advanced"
}
```

UI:

```txt
Title
 ├── Basic
 └── Advanced ▼

Subtitle
 ├── Basic
 └── Advanced ▼
```

---

## Basic Controls (Always Visible)

### Content

Include:

- Text
- Semantic tag
- Text transform
- Max width

Example:

```txt
Text:
Building a Real-Time MQTT Dashboard

Semantic:
H1 | H2 | H3 | P | Span

Transform:
Normal
Uppercase
Lowercase
Capitalize

Max Width:
Auto | 400px | 600px | 800px | 100%
```

---

## Typography

Visible:

- Font family
- Weight
- Size
- Line height
- Letter spacing
- Color
- Alignment

---

## Layout

Visible:

- Margin
- Padding
- Width

---

# Advanced Controls (Collapsed)

## Typography Advanced

Add:

- Font style
- Word spacing
- Text shadow
- Text stroke
- Variable font axes

Schema:

```ts
textShadow = {
 x:number
 y:number
 blur:number
 color:string
}
```

---

## Layout Advanced

Add:

- Position
- Z-index
- Overflow
- Min/max width
- Min/max height

---

## Appearance Advanced

Add:

- Background
- Border
- Radius
- Blend mode
- Opacity

---

## Interaction Advanced

Add:

- Entrance animation
- Hover animation
- Delay
- Duration
- Easing

Supported:

- Fade
- Slide
- Zoom
- Blur
- Rotate

---

## Accessibility Advanced

Add:

- ARIA labels
- Role
- Contrast checker
- SEO warnings
- Multiple H1 warnings

---

## Advanced UX Requirements

Required:

- Persist collapsed state
- Search settings
- Favorites/pinned settings
- Lazy load advanced panels

---

# 2. Responsive Controls System

Every style property supports breakpoint overrides.

Old:

```txt
Font Size: 3rem
```

New:

```txt
Desktop | Tablet | Mobile
```

---

## Breakpoints

Defaults:

```txt
Desktop >=1280px
Tablet 768px–1279px
Mobile <768px
```

Allow customization globally.

---

## Responsive Storage

```ts
fontSize = {
 desktop:"5rem",
 tablet:"4rem",
 mobile:"2rem"
}
```

---

## Inheritance

Unset values inherit:

```txt
Mobile → Tablet → Desktop
```

---

## Responsive Preview

Editor preview modes:

- Desktop
- Tablet
- Mobile

Canvas updates automatically.

---

## Responsive Properties Required

Typography:

- Font size
- Line height
- Letter spacing
- Word spacing
- Alignment
- Max width

Layout:

- Margin
- Padding
- Width
- Height
- Position

Visibility:

- Hide on desktop
- Hide on tablet
- Hide on mobile

---

# 3. Suggested Final Organization

Standardized structure:

```txt
Title Component / Subtitle Component

├── Content
│      Text
│      Semantic tag
│      Transform
│      Max width
│
├── Typography
│      Font family
│      Weight
│      Style
│      Size
│      Responsive size
│      Line height
│      Letter spacing
│      Word spacing
│      Color
│      Shadow
│      Stroke
│
├── Layout
│      Width
│      Height
│      Margin
│      Padding
│      Position
│      Z-index
│      Overflow
│
├── Appearance
│      Background
│      Border
│      Radius
│      Opacity
│      Blend mode
│
├── Interaction
│      Animation
│      Hover
│      Delay
│      Duration
│      Easing
│
├── Responsive
│      Desktop
│      Tablet
│      Mobile
│      Visibility
│
└── Accessibility
       Semantic checks
       Contrast checks
       ARIA
```

---

# Implementation Requirements

All configs serialize as:

```ts
{
 content:{},
 typography:{},
 layout:{},
 appearance:{},
 interaction:{},
 responsive:{},
 accessibility:{}
}
```

Requirements:

- Reusable across Title and Subtitle
- Debounced updates
- Persist editor state
- Minimize rerenders
- Extensible architecture

---

# Success Criteria

Users should:

✓ Edit Title or Subtitle in <10 seconds  
✓ Configure advanced typography without code  
✓ Build responsive text layouts visually  
✓ Reuse patterns across components  
✓ Access advanced controls without clutter
