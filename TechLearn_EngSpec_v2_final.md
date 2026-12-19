# Engineering Specification

**Project:** TechLearn — Self-Hosted Interactive Engineering Learning Platform
**Document Type:** Engineering Specification (EngSpec)
**Version:** 2.0 — Final
**Status:** All design decisions confirmed

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Goals & Success Metrics](#3-goals--success-metrics)
4. [User Personas](#4-user-personas)
5. [Confirmed Design Decisions](#5-confirmed-design-decisions)
6. [System Architecture](#6-system-architecture)
7. [Frontend Architecture](#7-frontend-architecture)
8. [Backend Architecture](#8-backend-architecture)
9. [Page Builder — Component Architecture](#9-page-builder--component-architecture)
10. [Component Library](#10-component-library)
11. [Interactivity Engine](#11-interactivity-engine)
12. [MQTT Architecture](#12-mqtt-architecture)
13. [Database Schemas — MongoDB](#13-database-schemas--mongodb)
14. [State Management](#14-state-management)
15. [Storage Architecture](#15-storage-architecture)
16. [Video Pipeline — FFmpeg Transcoding](#16-video-pipeline--ffmpeg-transcoding)
17. [Full-Text Search](#17-full-text-search)
18. [Versioning Strategy](#18-versioning-strategy)
19. [Editing Lock System](#19-editing-lock-system)
20. [Publishing Workflow](#20-publishing-workflow)
21. [API Design](#21-api-design)
22. [Security](#22-security)
23. [Analytics Design](#23-analytics-design)
24. [Simulation Architecture](#24-simulation-architecture)
25. [Deployment Architecture](#25-deployment-architecture)
26. [Scalability Plan](#26-scalability-plan)
27. [MVP Scope](#27-mvp-scope)
28. [Implementation Phases](#28-implementation-phases)
29. [Future Roadmap — AI Integration](#29-future-roadmap--ai-integration)
30. [Risks & Technical Challenges](#30-risks--technical-challenges)
31. [Acceptance Criteria](#31-acceptance-criteria)

---

## 1. Executive Summary

TechLearn is a self-hosted, full-stack interactive learning platform purpose-built for electronics, engineering, science, and coding education. It combines a visual drag-and-drop page builder with a structured CMS publishing workflow, live telemetry visualisation via MQTT, and learner progress tracking — all running on a single organisation's own infrastructure with no external cloud dependencies at runtime.

The platform is publicly accessible without login for reading. Quiz and poll participation requires an account. The builder enforces hard editing locks (one editor at a time, only admin can force-release). Tutorials are single scrolling pages stored as JSON trees. Full-text search indexes component content. Video supports both self-hosted (with FFmpeg transcoding) and external embeds. Styling is governed by a global admin-configured theme. MQTT supports both an internal Mosquitto broker (bridged to external brokers) and direct external broker connections, both functional in v1.0. Deployment is documented as both Docker Compose (one container per service) and bare-metal systemd.

---

## 2. Problem Statement

Existing platforms force a choice between rich publishing, technical notebooks, LMS structure, and visual builders — none supports all simultaneously on self-hosted infrastructure. No platform allows an engineering educator to visually build an interactive tutorial embedding a live MQTT sensor feed, a circuit simulation, a syntax-highlighted code block, and a quiz — without writing code — while managing a publishing workflow and storing everything on their own server.

TechLearn solves this for a single organisation.

---

## 3. Goals & Success Metrics

| Goal | Metric |
|---|---|
| Authors build tutorials without writing code | ≥ 90% of component config reachable via sidebar |
| Live MQTT data visible within 2 seconds of message | Broker message → widget update latency < 2s |
| Tutorial pages load fast | < 2s on localhost; < 4s on LAN |
| Full-text search returns results | < 500ms for 10,000 tutorial index |
| Publishing workflow enforced | No content bypasses Author → Editor → Admin → Publish |
| Editing lock prevents conflicts | Second opener sees locked-by message; cannot access builder |
| Progress persists for logged-in users | Resume reading restores to last tracked block |
| Anonymous progress survives session | localStorage preserves scroll position until browser clear |

---

## 4. User Personas

### 4.1 Admin
Manages the platform. Configures the global site theme, MQTT brokers, video upload size limits, approves publications, manages users, force-releases editing locks, monitors analytics.

### 4.2 Author
Creates tutorials using the visual builder. Owns their tutorials. Can submit for review but cannot publish. Can save drafts and restore versions.

### 4.3 Editor
Reviews submitted tutorials. Can edit any tutorial regardless of author. Approves for admin sign-off or requests changes. Cannot publish.

### 4.4 Admin (content)
Approves reviewed tutorials and publishes them. Can edit any tutorial. Can force-release builder locks.

### 4.5 Viewer / Student (authenticated)
Reads published tutorials. Progress tracked to DB. Can participate in quizzes and polls.

### 4.6 Anonymous Visitor
Reads published tutorials. Progress tracked to localStorage only (lost on browser clear). Cannot participate in quizzes or polls — prompted to log in.

---

## 5. Confirmed Design Decisions

This section records all finalised decisions as the canonical reference for implementation.

| Decision | Specification |
|---|---|
| Multi-tenancy | Single organisation — no tenant isolation |
| Public access | Published tutorials readable without login |
| Anonymous progress | localStorage only — not persisted to DB |
| Quiz/poll for anonymous | Login required — unauthenticated users see a prompt |
| Tutorial structure | Single scrolling page — no multi-page lessons |
| Editing | Hard lock — one editor at a time; only admin force-releases |
| Lock timeout | 30 minutes inactivity auto-releases lock |
| MQTT brokers | Both internal (Mosquitto) and external, both in v1.0 |
| MQTT bridge | Internal Mosquitto bridges to external brokers via `mosquitto.conf` bridge config |
| Video | Both self-hosted and external embeds (YouTube/Vimeo) in v1.0 |
| Video transcoding | FFmpeg background job → MP4/H.264 |
| Video file size limit | Configurable by admin in settings (stored in `platform_settings`) |
| Deployment | Docker Compose (one container per service) + bare-metal systemd, both documented |
| Containers | nginx, FastAPI, MongoDB, Redis, Mosquitto — five services |
| Search | Full-text across title, description, tags, and all component text content |
| Paragraph richness | Plain text only — no inline rich text editor; formatting via component choice |
| Styling | Global admin-configured theme only — authors cannot override per-component |
| Content ownership | Authors own their tutorials; editors and admins can edit any tutorial |
| Email notifications | In-app only — no SMTP/email |
| Course enrolment | Standalone tutorials only — no course sequences |
| CDN libraries | Acceptable — Plotly, MathJax, Leaflet, PhET, Falstad may load from CDN |
| Simulation strategy | Iframe embeds in v1.0; native simulations in v2.0+ |

---

## 6. System Architecture

### 6.1 High-Level Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                            TechLearn Platform                                │
│                                                                              │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │  Vue 3 + PrimeVue + Tailwind  (SPA, served by nginx)                │    │
│  │  Page Builder │ Tutorial Viewer │ Admin Dashboard │ Progress UI     │    │
│  └─────────────────────────────┬────────────────────────────────────────┘    │
│                                │ HTTPS + WSS                                 │
│  ┌─────────────────────────────▼────────────────────────────────────────┐    │
│  │  FastAPI (Python 3.11+)                                              │    │
│  │  REST API │ WebSocket hub │ MQTT bridge │ Auth │ Publishing engine  │    │
│  │  Search indexer │ FFmpeg job queue │ Lock manager                   │    │
│  └──────┬────────────────┬────────────────┬────────────────┬───────────┘    │
│         │                │                │                │                 │
│  ┌──────▼──────┐  ┌───────▼──────┐  ┌─────▼────────┐  ┌──▼─────────────┐  │
│  │  MongoDB    │  │  Redis       │  │  Mosquitto   │  │  Local Storage │  │
│  │             │  │  Cache +     │  │  Internal    │  │  /var/techlearn │  │
│  │  tutorials  │  │  pub/sub +   │  │  MQTT broker │  │  assets/       │  │
│  │  versions   │  │  sessions +  │  │  + bridge to │  │  videos/       │  │
│  │  users      │  │  locks +     │  │  external    │  │  originals/    │  │
│  │  analytics  │  │  search idx  │  │  brokers     │  │  transcoded/   │  │
│  │  progress   │  │              │  │              │  │                │  │
│  └─────────────┘  └──────────────┘  └──────────────┘  └────────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
         │  TCP/WS to external brokers
         ▼
External MQTT brokers (user-owned field sensors, AWS stations, etc.)
```

### 6.2 Request Flow — Anonymous Tutorial View

```
Browser (no cookie/JWT)
  │  GET /tutorial/weather-station-calibration
  ▼
nginx → serves Vue SPA (index.html)
  │  SPA detects slug → GET /api/v1/tutorials/by-slug/{slug}
  ▼
FastAPI → checks Redis cache
  ├── Cache hit  → return published page_tree JSON immediately
  └── Cache miss → query MongoDB published_version_id
                   → cache in Redis (TTL 1 hour)
                   → return JSON
Vue SPA renders page_tree:
  ├── Static blocks render immediately (no auth required)
  ├── MQTT widgets open WSS → FastAPI WebSocket hub
  └── Quiz/poll blocks render with "Log in to participate" prompt
      (no auth gate on page render — only on quiz submit)
```

### 6.3 Request Flow — Builder (Authenticated Author)

```
Browser (JWT in memory)
  │  GET /builder/:tutorialId
  ▼
FastAPI → validate JWT → check tutorial lock status (Redis)
  ├── Not locked → acquire lock (Redis SET NX, TTL 30min)
  │                → return working page_tree
  └── Locked by X → return 423 Locked + { locked_by: "jsmith", since: "..." }
                     Vue shows "Locked by jsmith" modal — builder not opened
```

---

## 7. Frontend Architecture

### 7.1 Technology Stack

| Layer | Library | Version | Purpose |
|---|---|---|---|
| Framework | Vue 3 | ≥ 3.4 | Composition API, `<script setup>` |
| UI components | PrimeVue | ≥ 4.x | Forms, tables, toasts, dialogs |
| CSS | Tailwind CSS | ≥ 3.x | Utility-first layout |
| State | Pinia | ≥ 2.x | Global stores |
| Router | Vue Router | ≥ 4.x | SPA navigation |
| Drag-and-drop | Interact.js + GridStack.js | Latest stable | Builder canvas |
| Charts | Highcharts | ≥ 11.x | All chart types in widgets |
| MQTT | Paho MQTT.js | ≥ 1.1 | WSS live data in viewer |
| Math | KaTeX | ≥ 0.16 | Equation rendering (CDN) |
| Code highlighting | Prism.js | Latest | Syntax highlighting (CDN) |
| Diagrams | Mermaid.js | ≥ 10.x | Mermaid diagrams (CDN) |
| 3D | Three.js | ≥ 0.160 | 3D model viewer |
| Maps | Leaflet.js | ≥ 1.9 | Interactive maps (CDN) |

### 7.2 Application Modes

**Builder Mode** (`/builder/:tutorialId`)
- Full-screen GridStack.js canvas
- Left panel: component palette + layers tree
- Right panel: global-theme-aware property editor (no per-component colour/font overrides)
- Top bar: undo/redo, preview toggle, save draft, submit for review
- Lock acquired on open; heartbeat ping every 5 minutes to extend Redis TTL

**Viewer Mode** (`/tutorial/:slug`)
- Clean reading layout
- Progress tracking via `IntersectionObserver` (writes to localStorage for anon; DB for authed)
- MQTT widgets connect via Paho MQTT.js over WSS
- Quiz/poll: renders component but submit button shows "Log in to participate" for unauthenticated users

### 7.3 Routing

```
/                              → Tutorial catalogue (public)
/tutorial/:slug                → Tutorial viewer (public)
/search?q=                     → Full-text search results (public)
/builder/:tutorialId           → Page builder (auth: author/editor/admin)
/builder/new                   → New tutorial (auth: author/editor/admin)
/dashboard                     → Author/editor dashboard
/admin                         → Admin panel
/admin/users                   → User management
/admin/analytics               → Analytics
/admin/assets                  → Media library
/admin/mqtt                    → MQTT broker configuration
/admin/settings                → Platform settings (theme, upload limits)
/login                         → Login
/register                      → Registration (if open registration enabled)
/profile                       → Learner profile + progress
```

### 7.4 Global Theme System

The admin configures a site-wide theme in `/admin/settings`. Theme values are stored in MongoDB `platform_settings` and served via `GET /api/v1/settings/theme`. The Vue app loads this on startup and injects values as CSS custom properties on `:root`:

```css
:root {
  --brand-primary:     #1a73e8;
  --brand-secondary:   #34a853;
  --brand-accent:      #fbbc04;
  --background:        #ffffff;
  --surface:           #f8f9fa;
  --text-primary:      #202124;
  --text-secondary:    #5f6368;
  --font-family:       'Inter', sans-serif;
  --border-radius:     8px;
  --hero-bg:           #1a1a2e;
  --code-theme:        'tomorrow';
}
```

All component blocks reference these variables. Authors have no per-component colour or font controls — all visual consistency enforced by the global theme.

### 7.5 Pinia Store Domains

| Store | Responsibility |
|---|---|
| `authStore` | JWT, user profile, role, login/logout |
| `builderStore` | Page tree, undo/redo stack, selected block, dirty flag, lock state |
| `tutorialStore` | Tutorial metadata, publish status, version list |
| `mqttStore` | Active connections, topic→data map, connection status |
| `progressStore` | Read percentage, last position (localStorage + DB sync) |
| `analyticsStore` | Event queue (batched to API every 30s) |
| `assetStore` | Media library, upload queue, transcoding status |
| `themeStore` | Global CSS variables from `/api/v1/settings/theme` |
| `notificationStore` | In-app toast queue |
| `searchStore` | Search query, results, pagination |

---

## 8. Backend Architecture

### 8.1 FastAPI Application Structure

```
backend/
├── main.py                       ← FastAPI app, lifespan, router registration
├── config.py                     ← pydantic-settings (.env)
├── dependencies.py               ← Auth deps, DB/cache injection
│
├── routers/
│   ├── auth.py                   ← /api/v1/auth/*
│   ├── tutorials.py              ← /api/v1/tutorials/*
│   ├── pages.py                  ← /api/v1/tutorials/{id}/page-tree
│   ├── versions.py               ← /api/v1/tutorials/{id}/versions
│   ├── assets.py                 ← /api/v1/assets/*
│   ├── users.py                  ← /api/v1/users/* (admin)
│   ├── progress.py               ← /api/v1/progress/*
│   ├── analytics.py              ← /api/v1/analytics/*
│   ├── mqtt_config.py            ← /api/v1/mqtt/brokers/*
│   ├── publishing.py             ← /api/v1/tutorials/{id}/submit|approve|publish
│   ├── search.py                 ← /api/v1/search
│   ├── locks.py                  ← /api/v1/tutorials/{id}/lock (admin force-release)
│   ├── settings.py               ← /api/v1/settings/* (theme, upload limits)
│   └── health.py                 ← /api/v1/health
│
├── websockets/
│   ├── hub.py                    ← WebSocket connection manager
│   └── mqtt_bridge.py            ← MQTT → Redis pub/sub → WebSocket fan-out
│
├── services/
│   ├── mqtt_service.py           ← aiomqtt subscriber for external brokers
│   ├── cache_service.py          ← Redis helpers (tutorial cache, theme cache)
│   ├── lock_service.py           ← Builder lock acquire/release/heartbeat
│   ├── search_service.py         ← Full-text index update + query
│   ├── version_service.py        ← Snapshot, diff, restore
│   ├── publishing_service.py     ← Workflow state machine
│   ├── asset_service.py          ← File storage, Pillow image optimisation
│   ├── video_service.py          ← FFmpeg transcoding job management
│   └── analytics_service.py     ← Event ingestion + aggregation
│
├── workers/
│   └── ffmpeg_worker.py          ← Background thread pool for FFmpeg jobs
│
├── models/                       ← Pydantic v2 models
├── db/
│   ├── mongodb.py                ← Motor async client
│   └── redis.py                  ← redis-py async client
└── utils/
    ├── slug.py
    └── jwt.py
```

### 8.2 WebSocket Architecture

```
Frontend Paho MQTT.js widget
  │  WSS /ws/mqtt?broker_id=X&topic=weather/temp&token=JWT
  ▼
FastAPI WebSocket endpoint
  │  Validate JWT (or allow if tutorial is public + widget is read-only)
  │  Register in ConnectionManager[broker_id][topic] → {ws}
  ▼
Redis pub/sub channel: mqtt:{broker_id}:{topic}
  ▲
FastAPI MQTT bridge (aiomqtt — external brokers)
  │  Per broker_id: aiomqtt subscription → on message → PUBLISH to Redis
  ▲
Mosquitto internal broker
  │  Receives from field sensors directly OR via bridge from external brokers
  │  FastAPI also subscribes to internal broker topics via aiomqtt
```

### 8.3 FFmpeg Worker

```
Upload endpoint receives video file
  │
  ├── Save original to /var/techlearn/videos/originals/{asset_id}.{ext}
  ├── Create asset DB record (status: 'processing')
  └── Enqueue FFmpeg job → background ThreadPoolExecutor

FFmpeg job:
  ffmpeg -i original.{ext} \
         -c:v libx264 -crf 23 -preset medium \
         -c:a aac -b:a 128k \
         -movflags +faststart \
         transcoded/{asset_id}.mp4

On completion:
  → Update asset DB record (status: 'ready', transcoded_path: ...)
  → Emit WebSocket notification to uploader's session
  → Delete original (configurable — default: keep)

On failure:
  → Update asset DB record (status: 'failed', error: ...)
  → Notify uploader via in-app notification
```

---

## 9. Page Builder — Component Architecture

### 9.1 Page Tree JSON Structure

All page content stored as JSON — never HTML. Root structure:

```json
{
  "schema_version": "1.0",
  "layout": [
    {
      "id": "block_001",
      "type": "hero",
      "grid":          { "x": 0, "y": 0, "w": 12, "h": 4 },
      "display_order": 0,
      "visible":       true,
      "props": {
        "title":    "Weather Station Calibration",
        "subtitle": "A step-by-step technical guide"
      },
      "children": []
    },
    {
      "id": "block_002",
      "type": "mqtt_chart",
      "grid":          { "x": 0, "y": 4, "w": 6, "h": 5 },
      "display_order": 1,
      "visible":       true,
      "props": {
        "broker_id":      "broker_abc123",
        "topic":          "weather/temp",
        "qos":            1,
        "chart_type":     "line",
        "window_seconds": 60,
        "y_label":        "Temperature (°C)",
        "thresholds":     [{ "value": 30, "color": "#ff4444", "label": "High" }]
      },
      "children": []
    }
  ]
}
```

**Key rules:**
- No `style` object on any block — all styling derives from global CSS variables
- `children[]` used only by container components (tabs, accordions, cards)
- Maximum nesting depth: 3 levels
- `display_order` controls mobile stacking sequence (independent of `grid` position)
- `visible: false` hides block in preview/viewer (not deleted — used by Interactivity Engine)

### 9.2 Grid System

- GridStack.js: 12-column grid, 50px row height unit
- Each block occupies `{ x, y, w, h }` — integers in grid units
- Dragging/resizing updates `grid` in `builderStore` in real-time
- Mobile viewer (< 768px): all blocks stack vertically sorted by `display_order`; `grid` values ignored

### 9.3 Undo / Redo Stack

```typescript
// builderStore.ts
interface BuilderStore {
  pageTree:    PageTree
  undoStack:   PageTree[]    // max depth: 50
  redoStack:   PageTree[]
  selectedId:  string | null
  isDirty:     boolean
  isSaving:    boolean
  lockInfo:    { locked_by: string; since: string } | null
  previewMode: 'edit' | 'preview' | 'mobile'
}
```

Every structural change (add, delete, move, resize, prop edit) pushes a deep clone to `undoStack`. At depth 50, oldest entry is shifted out. Autosave fires 3 seconds after last change (debounced).

### 9.4 Property Sidebar

- Renders dynamically from selected block's `ComponentSchema`
- `ComponentSchema` is a JSON definition of configurable fields (label, type, options)
- All form elements are PrimeVue components: InputText, Dropdown, ColorPicker (for theme-neutral values like threshold colours), InputNumber, ToggleButton
- Global theme colours NOT exposed as per-component overrides
- Advanced panel: raw JSON editor of entire `props` object (collapsed by default)
- No scripting capability exposed to authors

### 9.5 Search Index Extraction

When a tutorial page tree is saved, `search_service.extract_text(page_tree)` recursively walks the tree and extracts text from all text-bearing props:

```python
TEXT_BEARING_PROPS = {
    'hero':      ['title', 'subtitle'],
    'heading':   ['text'],
    'paragraph': ['text'],
    'code_block':['code'],
    'quiz':      ['questions[].question_text', 'questions[].options[].text'],
    'timeline':  ['events[].title', 'events[].description'],
    # ... all text-bearing components
}
```

Extracted text concatenated and stored in `tutorials.search_text` field. MongoDB Atlas Search or native `$text` index on this field powers full-text queries.

---

## 10. Component Library

### 10.1 Content Components

| Type | Key Props | Grid Default | Notes |
|---|---|---|---|
| `hero` | title, subtitle, cta_label, cta_url | 12×4 | Background from theme `--hero-bg` |
| `heading` | text, level (h1–h6), alignment | 12×1 | Plain text; no inline formatting |
| `paragraph` | text, alignment | 12×2 | Plain text; no rich text editor |
| `image` | asset_id, alt, fit (cover/contain), caption | 6×4 | Served from local storage |
| `video` | source_type (local/external), asset_id OR embed_url, autoplay, controls | 8×5 | See Section 16 |
| `table` | columns[], rows[][], pagination, sortable | 12×4 | |
| `pdf_viewer` | asset_id, initial_page, zoom | 8×6 | |
| `download` | asset_id, label, description | 4×1 | |

### 10.2 Engineering / Telemetry Components

| Type | Key Props | Grid Default |
|---|---|---|
| `mqtt_chart` | broker_id, topic, qos, chart_type, window_seconds, thresholds[] | 6×5 |
| `mqtt_value` | broker_id, topic, label, unit, decimal_places, thresholds[] | 3×2 |
| `mqtt_gauge` | broker_id, topic, min, max, label, unit, color_zones[] | 3×3 |
| `sensor_feed` | broker_id, topics[], refresh_interval, display_mode | 6×4 |
| `telemetry_dashboard` | broker_id, widgets[] (nested) | 12×8 |
| `highcharts_static` | chart_config (Highcharts JSON), static_data | 6×5 |

### 10.3 Technical Components

| Type | Key Props | Grid Default |
|---|---|---|
| `code_block` | language, code, line_numbers, copy_button | 12×4 |
| `mermaid` | diagram_source | 10×5 |
| `math_equation` | latex_source, display (inline/block) | 8×2 |
| `html_embed` | html, css, js | 8×5 |

> `html_embed` renders in `<iframe sandbox="allow-scripts">` — no parent frame access.

### 10.4 Interactive Components

| Type | Key Props | Grid Default | Auth required |
|---|---|---|---|
| `quiz` | questions[], pass_score, show_answers, retry | 10×6 | Submit requires login |
| `poll` | question, options[], show_results_after | 6×4 | Submit requires login |
| `tabs` | tab_labels[], children_map{} | 12×6 | No |
| `accordion` | items[] (title, content), default_open | 10×4 | No |
| `timeline` | events[] (date, title, description, icon) | 10×6 | No |
| `button` | label, action_type (url/anchor/rule), style | 3×1 | No |
| `animation` | type, trigger (scroll/click/auto), duration | 6×4 | No |

### 10.5 Simulation Components (iframe embeds — v1.0)

| Type | Embed Source | Grid Default |
|---|---|---|
| `sim_electronics` | Falstad Circuit Simulator | 10×8 |
| `sim_physics` | PhET Interactive Simulations | 10×8 |
| `sim_embedded` | Wokwi | 10×8 |
| `sim_signal` | Custom Highcharts + DSP.js | 10×6 |
| `sim_weather` | Custom Vue + Highcharts | 10×6 |
| `sim_control` | JSXGraph | 10×6 |

### 10.6 3D & Map Components

| Type | Engine | Grid Default |
|---|---|---|
| `model_3d` | Three.js GLTFLoader | 8×6 |
| `map_interactive` | Leaflet.js | 8×6 |

---

## 11. Interactivity Engine

### 11.1 Rule Schema

Stored in `tutorials.interactivity_rules[]`:

```json
{
  "id": "rule_001",
  "name": "High temperature alert",
  "enabled": true,
  "trigger": {
    "type": "mqtt_threshold",
    "broker_id": "broker_abc123",
    "topic": "weather/temp",
    "operator": "gt",
    "value": 30
  },
  "conditions": [
    {
      "type": "time_of_day",
      "operator": "between",
      "value": ["06:00", "20:00"]
    }
  ],
  "actions": [
    {
      "type": "show_alert",
      "message": "Temperature exceeded 30°C",
      "severity": "warn"
    },
    {
      "type": "update_component",
      "target_id": "block_002",
      "property": "highlighted",
      "value": true
    },
    {
      "type": "trigger_animation",
      "target_id": "block_005",
      "animation": "pulse"
    }
  ]
}
```

### 11.2 Supported Triggers

| Type | Description |
|---|---|
| `mqtt_threshold` | MQTT value crosses threshold (`gt`, `lt`, `gte`, `lte`, `eq`) |
| `mqtt_equals` | MQTT value equals string/number |
| `page_scroll` | Reader scrolls past N% of page |
| `component_click` | Reader clicks a specific block |
| `quiz_completed` | Reader submits quiz (variants: `passed`, `failed`, `any`) |
| `timer` | Fires N seconds after page load |

### 11.3 Supported Actions

| Type | Description |
|---|---|
| `show_alert` | PrimeVue Toast (info/warn/error) |
| `update_component` | Set any `props` key on a target block |
| `trigger_animation` | Run named animation on a block |
| `scroll_to` | Smooth scroll to target block |
| `show_component` | Set `visible: true` |
| `hide_component` | Set `visible: false` |
| `update_chart` | Push data point to Highcharts instance |
| `navigate_url` | Navigate to internal anchor or external URL |

Rules evaluated client-side in the viewer by `useInteractivity` composable. MQTT-triggered rules evaluated in `mqttStore.onMessage()`. No round-trips to server required.

---

## 12. MQTT Architecture

### 12.1 Broker Architecture

```
Internal Mosquitto (container: mosquitto)
  Port 1883: TCP (internal Docker network only)
  Port 9001: WebSocket (not exposed externally — accessed via nginx /ws/mqtt)

  Bridge config (mosquitto.conf):
    connection external_broker_1
    address {external_host}:{external_port}
    topic # in 0       ← subscribe all topics from external, republish internally
    remote_username {u}
    remote_password {p}

External brokers:
  FastAPI aiomqtt service subscribes directly (parallel to Mosquitto bridge)
  Both paths deliver to Redis pub/sub for WebSocket fan-out
```

### 12.2 MQTT Data Flow

```
External broker publishes: weather/temp = "28.4"
    │
    ├── Path A: Mosquitto bridge → internal broker → FastAPI aiomqtt internal sub
    │                                               → Redis PUBLISH mqtt:broker1:weather/temp
    │
    └── Path B: FastAPI aiomqtt external sub (direct connection)
                                               → Redis PUBLISH mqtt:broker1:weather/temp
                                               (deduplication via message ID)

Redis pub/sub → FastAPI WebSocket hub
    → fan-out to all WSS clients subscribed to that broker_id + topic
    → Paho MQTT.js in browser → mqttStore.onMessage()
    → Vue component reactivity → Highcharts update
```

### 12.3 Deduplication

Both bridge and direct paths may deliver the same message. A short-lived Redis key `mqtt:dedup:{broker_id}:{msg_id}` with 5-second TTL prevents double fan-out:

```python
async def handle_mqtt_message(broker_id, topic, payload, msg_id):
    dedup_key = f"mqtt:dedup:{broker_id}:{msg_id}"
    if await redis.set(dedup_key, "1", nx=True, ex=5):
        # First delivery — process
        await redis.set(f"mqtt:latest:{broker_id}:{topic}", payload, ex=3600)
        await redis.publish(f"mqtt:{broker_id}:{topic}", payload)
    # else: duplicate — discard silently
```

### 12.4 Broker Configuration (Admin)

```json
{
  "_id": "ObjectId",
  "name": "Lab Sensors",
  "type": "external",
  "url": "ws://192.168.1.100:9001",
  "username": "optional",
  "password_encrypted": "fernet_encrypted_string",
  "qos_default": 1,
  "reconnect_delay_ms": 3000,
  "bridge_enabled": true,
  "active": true,
  "created_by": "ObjectId",
  "created_at": "ISODate"
}
```

Internal Mosquitto broker has a fixed entry in the DB with `"type": "internal"` — not deletable via API.

---

## 13. Database Schemas — MongoDB

### 13.1 `platform_settings` Collection (singleton)

```json
{
  "_id": "ObjectId",
  "theme": {
    "brand_primary":   "#1a73e8",
    "brand_secondary": "#34a853",
    "brand_accent":    "#fbbc04",
    "background":      "#ffffff",
    "surface":         "#f8f9fa",
    "text_primary":    "#202124",
    "text_secondary":  "#5f6368",
    "font_family":     "Inter",
    "border_radius":   "8px",
    "hero_bg":         "#1a1a2e",
    "code_theme":      "tomorrow"
  },
  "video_max_upload_mb": 500,
  "open_registration":   true,
  "site_name":           "TechLearn",
  "site_description":    "Interactive Engineering Tutorials",
  "updated_at":          "ISODate",
  "updated_by":          "ObjectId"
}
```

---

### 13.2 `users` Collection

```json
{
  "_id":             "ObjectId",
  "username":        "string (unique)",
  "email":           "string (unique)",
  "hashed_password": "string (bcrypt, cost 12)",
  "full_name":       "string",
  "role":            "admin | author | editor | viewer | student",
  "is_active":       "boolean",
  "created_at":      "ISODate",
  "last_login":      "ISODate"
}
```

**Indexes:** `{ email: 1 }` unique, `{ username: 1 }` unique, `{ role: 1 }`

---

### 13.3 `tutorials` Collection

```json
{
  "_id":                  "ObjectId",
  "slug":                 "string (unique, URL-safe)",
  "title":                "string",
  "subtitle":             "string",
  "description":          "string",
  "search_text":          "string (extracted from page_tree — indexed for $text search)",
  "category":             "string",
  "tags":                 ["string"],
  "author_id":            "ObjectId → users",
  "status":               "draft | in_review | approved | published | archived",
  "current_version_id":   "ObjectId → versions",
  "published_version_id": "ObjectId → versions | null",
  "created_at":           "ISODate",
  "updated_at":           "ISODate",
  "published_at":         "ISODate | null",
  "metadata": {
    "seo_title":           "string",
    "seo_description":     "string",
    "og_image_asset_id":   "ObjectId → assets | null",
    "read_time_minutes":   "integer",
    "difficulty":          "beginner | intermediate | advanced"
  },
  "workflow": {
    "submitted_at":   "ISODate | null",
    "submitted_by":   "ObjectId | null",
    "reviewed_by":    "ObjectId | null",
    "reviewed_at":    "ISODate | null",
    "approved_by":    "ObjectId | null",
    "approved_at":    "ISODate | null",
    "review_notes":   "string | null"
  },
  "interactivity_rules": ["...rule objects..."]
}
```

**Indexes:** `{ slug: 1 }` unique, `{ status: 1 }`, `{ author_id: 1 }`, `{ tags: 1 }`, `{ category: 1 }`, `$text` on `{ title, description, search_text }`

---

### 13.4 `versions` Collection

```json
{
  "_id":            "ObjectId",
  "tutorial_id":    "ObjectId → tutorials",
  "version_number": "integer (auto-increment per tutorial)",
  "created_at":     "ISODate",
  "created_by":     "ObjectId → users",
  "label":          "string | null",
  "type":           "autosave | manual | published",
  "page_tree":      { "schema_version": "1.0", "layout": [...] },
  "diff_summary":   "string"
}
```

**Indexes:** `{ tutorial_id: 1, version_number: -1 }`, `{ tutorial_id: 1, type: 1 }`

Retention policy: autosave versions auto-deleted beyond the 20 most recent per tutorial. Manual and published versions retained permanently.

---

### 13.5 `assets` Collection

```json
{
  "_id":             "ObjectId",
  "filename":        "string",
  "original_name":   "string",
  "mime_type":       "string",
  "asset_type":      "image | video | pdf | other",
  "size_bytes":      "integer",
  "storage_path":    "string",
  "thumbnail_path":  "string | null",
  "optimized_path":  "string | null",
  "transcoded_path": "string | null",
  "transcode_status":"pending | processing | ready | failed | n_a",
  "embed_url":       "string | null",
  "width":           "integer | null",
  "height":          "integer | null",
  "uploaded_by":     "ObjectId → users",
  "uploaded_at":     "ISODate",
  "tags":            ["string"],
  "alt_text":        "string"
}
```

**Indexes:** `{ uploaded_by: 1 }`, `{ asset_type: 1 }`, `{ uploaded_at: -1 }`, `{ transcode_status: 1 }`

---

### 13.6 `builder_locks` — Stored in Redis (not MongoDB)

```
Key:   lock:tutorial:{tutorial_id}
Value: JSON { "locked_by_id": "...", "locked_by_name": "...", "since": "ISO" }
TTL:   1800 seconds (30 minutes)
Type:  Redis String, SET NX (only set if not exists)

Heartbeat: builder pings PUT /api/v1/tutorials/{id}/lock/heartbeat every 5 minutes
           → EXPIRE lock:tutorial:{id} 1800  (resets TTL)

Force release (admin): DELETE lock:tutorial:{id}
                        audit log: lock.force_released
```

---

### 13.7 `progress` Collection

```json
{
  "_id":              "ObjectId",
  "user_id":          "ObjectId → users",
  "tutorial_id":      "ObjectId → tutorials",
  "read_percentage":  "float (0.0–100.0)",
  "last_block_id":    "string (block id at last scroll position)",
  "started_at":       "ISODate",
  "last_accessed":    "ISODate",
  "completed":        "boolean",
  "completed_at":     "ISODate | null",
  "time_spent_seconds": "integer",
  "quiz_results": [
    {
      "quiz_block_id":  "string",
      "score":          "integer",
      "max_score":      "integer",
      "passed":         "boolean",
      "attempts":       "integer",
      "last_attempt":   "ISODate"
    }
  ]
}
```

**Indexes:** `{ user_id: 1, tutorial_id: 1 }` unique, `{ tutorial_id: 1 }`

**Anonymous progress:** stored entirely in `localStorage`:
```json
{
  "techlearn_progress": {
    "{tutorial_id}": {
      "read_percentage": 45.2,
      "last_block_id":   "block_008",
      "last_accessed":   "2025-03-10T14:32:00Z"
    }
  }
}
```

---

### 13.8 `analytics_events` Collection

```json
{
  "_id":         "ObjectId",
  "tutorial_id": "ObjectId",
  "user_id":     "ObjectId | null",
  "session_id":  "string (UUID, per browser session)",
  "event_type":  "view | scroll | quiz_attempt | poll_response | component_click | exit",
  "timestamp":   "ISODate",
  "data": {
    "read_percentage":      "float | null",
    "component_id":         "string | null",
    "quiz_score":           "integer | null",
    "time_on_page_seconds": "integer | null"
  }
}
```

**Indexes:** `{ tutorial_id: 1, timestamp: -1 }`, TTL index `{ timestamp: 1 }` expireAfterSeconds: 63072000 (2 years)

---

### 13.9 `mqtt_brokers` Collection

```json
{
  "_id":               "ObjectId",
  "name":              "string",
  "type":              "internal | external",
  "url":               "string",
  "username":          "string | null",
  "password_encrypted":"string | null",
  "qos_default":       "integer",
  "reconnect_delay_ms":"integer",
  "bridge_enabled":    "boolean",
  "active":            "boolean",
  "created_by":        "ObjectId",
  "created_at":        "ISODate"
}
```

---

## 14. State Management

### 14.1 `builderStore` Key Actions

```typescript
actions:
  loadTutorial(id)        // fetch page_tree, acquire lock
  addBlock(type, pos, parentId?)
  removeBlock(id)
  moveBlock(id, newGrid)
  resizeBlock(id, newSize)
  updateProp(id, key, value)
  reorderDisplay(id, newOrder)
  toggleVisible(id)
  undo()                  // pop undoStack → pageTree; push to redoStack
  redo()                  // pop redoStack → pageTree
  saveDraft()             // debounced 3s — POST page_tree, type=autosave
  saveManual(label?)      // explicit save — POST page_tree, type=manual
  releaseLock()           // called on beforeunload + logout
  heartbeat()             // setInterval 5min — PUT /lock/heartbeat
```

### 14.2 `progressStore` Key Actions

```typescript
actions:
  loadProgress(tutorialId)
    // if authed: GET /api/v1/progress/{id}
    // if anon:   read from localStorage

  updateProgress(tutorialId, percentage, blockId)
    // if authed: debounced PUT /api/v1/progress/{id} every 10s
    // if anon:   write to localStorage immediately

  submitQuiz(tutorialId, quizBlockId, answers)
    // requires auth — POST /api/v1/progress/{id}/quiz
    // if anon: show login prompt, do not submit
```

---

## 15. Storage Architecture

### 15.1 Directory Structure

```
/var/techlearn/
├── assets/
│   ├── images/
│   │   ├── originals/       ← uploaded file unchanged
│   │   ├── optimized/       ← WebP, max 1920px wide (Pillow)
│   │   └── thumbnails/      ← 200×200 WebP (Pillow)
│   ├── pdfs/
│   │   └── originals/
│   └── other/
│       └── originals/
├── videos/
│   ├── originals/           ← uploaded file
│   └── transcoded/          ← MP4/H.264 output from FFmpeg
└── tmp/                     ← in-progress uploads (cleaned on startup)
```

### 15.2 nginx Static Serving

Assets served directly by nginx — FastAPI not involved in file delivery:

```nginx
location /assets/ {
    alias /var/techlearn/assets/;
    expires 30d;
    add_header Cache-Control "public, immutable";
}

location /videos/ {
    alias /var/techlearn/videos/transcoded/;
    expires 7d;
    add_header Cache-Control "public";
    # Enable byte-range for video seeking:
    add_header Accept-Ranges bytes;
}
```

### 15.3 Storage Estimates at Scale (10,000 tutorials)

| Content | Avg per tutorial | 10,000 total |
|---|---|---|
| Images (optimized WebP) | ~2 MB | ~20 GB |
| Videos (transcoded MP4) | ~200 MB avg | ~2 TB |
| PDFs | ~1 MB | ~10 GB |
| MongoDB (page trees + versions) | ~100 KB | ~1 GB |
| **Total** | | **~2 TB** |

Video dominates. Admin-configured file size cap is critical for managing storage growth.

---

## 16. Video Pipeline — FFmpeg Transcoding

### 16.1 Self-Hosted Video Upload Flow

```
POST /api/v1/assets  (multipart, Content-Type: video/*)
  │
  ├── Validate MIME type against whitelist: mp4, mov, avi, mkv, webm, m4v
  ├── Check file size ≤ platform_settings.video_max_upload_mb
  ├── Save to /var/techlearn/videos/originals/{asset_id}.{ext}
  ├── Insert asset record (transcode_status: 'pending')
  ├── Return asset_id immediately (202 Accepted)
  └── Enqueue FFmpeg job in ThreadPoolExecutor

FFmpeg command:
  ffmpeg -i /originals/{id}.{ext} \
    -c:v libx264 -crf 23 -preset medium -profile:v main \
    -c:a aac -b:a 128k -ar 44100 \
    -movflags +faststart \
    -y /transcoded/{id}.mp4

On success: update asset (status='ready', transcoded_path, duration_seconds)
On failure: update asset (status='failed', error_message)
            send in-app notification to uploader
```

### 16.2 External Video Embed

Author pastes a URL (YouTube, Vimeo, or direct video URL). The `video` component stores `embed_url` in props. Viewer renders:
- YouTube: standard `<iframe>` embed
- Vimeo: standard `<iframe>` embed
- Direct URL: `<video>` element with `src`

No file upload involved. No transcoding. Asset record created with `asset_type: 'video_external'`.

### 16.3 Video Component Props

```json
{
  "source_type": "local | external",
  "asset_id":    "ObjectId | null",
  "embed_url":   "string | null",
  "autoplay":    false,
  "muted":       false,
  "controls":    true,
  "loop":        false,
  "caption":     "string"
}
```

---

## 17. Full-Text Search

### 17.1 Strategy

MongoDB native `$text` index on the `tutorials` collection. No external search service required at target scale.

### 17.2 Indexed Fields

```javascript
db.tutorials.createIndex({
  title:       "text",
  subtitle:    "text",
  description: "text",
  tags:        "text",
  search_text: "text"   // extracted component text — see Section 9.5
}, {
  weights: {
    title:       10,
    tags:        5,
    subtitle:    3,
    description: 2,
    search_text: 1
  },
  name: "full_text_search"
})
```

### 17.3 Index Update Trigger

`search_text` is re-extracted and updated whenever:
- Author saves a draft (debounced)
- Admin publishes a tutorial

### 17.4 Search API

```
GET /api/v1/search?q={query}&category={cat}&tags={tag1,tag2}&page=1&per_page=20
```

Response:
```json
{
  "data": [
    {
      "id": "...",
      "slug": "weather-station-calibration",
      "title": "...",
      "description": "...",
      "category": "...",
      "tags": [...],
      "score": 4.5,
      "published_at": "..."
    }
  ],
  "meta": { "total": 42, "page": 1, "per_page": 20 }
}
```

Only `status: 'published'` tutorials appear in search results.

---

## 18. Versioning Strategy

### 18.1 Version Types

| Type | Trigger | Retention |
|---|---|---|
| `autosave` | 3s after last change (debounced) | Last 20 per tutorial |
| `manual` | Author clicks "Save Version" | Permanent |
| `published` | Admin publishes tutorial | Permanent |

### 18.2 Version Operations

| Operation | Endpoint | Description |
|---|---|---|
| List versions | `GET /api/v1/tutorials/{id}/versions` | All versions, paginated |
| Get version | `GET /api/v1/tutorials/{id}/versions/{vid}` | Full page_tree |
| Restore | `POST /api/v1/tutorials/{id}/versions/{vid}/restore` | Creates new `manual` version from selected; does not delete history |
| Compare | `GET .../versions/compare?v1={v1}&v2={v2}` | Returns structured diff |
| Rollback to published | `POST /api/v1/tutorials/{id}/rollback` | Restores working draft to published_version_id |

### 18.3 Diff Format

```json
{
  "from_version": 12,
  "to_version": 13,
  "changes": [
    { "op": "add",    "block_id": "block_007", "type": "mqtt_chart" },
    { "op": "modify", "block_id": "block_002", "type": "heading",
      "changes": [{ "prop": "text",
                    "from": "Weather Station",
                    "to":   "Weather Station Calibration Guide" }] },
    { "op": "remove", "block_id": "block_005", "type": "image" }
  ]
}
```

---

## 19. Editing Lock System

### 19.1 Lock Lifecycle

```
Author opens /builder/{id}
  │
  ├── GET /api/v1/tutorials/{id}/lock (check status)
  │     → { locked: false }          → proceed
  │     → { locked: true, by: "jsmith", since: "14:30" }
  │          → Vue shows modal: "Locked by jsmith since 14:30.
  │            Contact admin to release."
  │            Builder canvas NOT rendered.
  │
  └── POST /api/v1/tutorials/{id}/lock/acquire
        → Redis SET NX lock:tutorial:{id} JSON EX 1800
        → 200 OK: lock acquired
        → 423 Locked: someone else acquired it in the race (race condition guard)

While editing:
  → setInterval 5 min → PUT /api/v1/tutorials/{id}/lock/heartbeat
    → Redis EXPIRE lock:tutorial:{id} 1800  (refresh TTL)

On exit (beforeunload / logout / navigate away):
  → DELETE /api/v1/tutorials/{id}/lock/release
    → Redis DEL lock:tutorial:{id}

Auto-release:
  → Redis TTL expires after 30 min inactivity (heartbeat stops)

Admin force-release:
  → DELETE /api/v1/admin/locks/{tutorial_id}
    → Redis DEL key
    → in-app notification to the evicted editor: "Your editing session was released by admin."
    → Unsaved work warning displayed to evicted user on their next action
```

### 19.2 Lock API Endpoints

```
GET    /api/v1/tutorials/{id}/lock              Check lock status (any role)
POST   /api/v1/tutorials/{id}/lock/acquire      Acquire lock (author/editor/admin)
PUT    /api/v1/tutorials/{id}/lock/heartbeat    Extend TTL (lock holder only)
DELETE /api/v1/tutorials/{id}/lock/release      Release lock (lock holder only)
DELETE /api/v1/admin/locks/{tutorial_id}        Force release (admin only)
GET    /api/v1/admin/locks                      List all active locks (admin only)
```

---

## 20. Publishing Workflow

### 20.1 Status State Machine

```
[Author]          [Editor / Admin]       [Admin]
   │                    │                   │
CREATE             REVIEW              APPROVE + PUBLISH
   │                    │                   │
 draft ─submit──▶ in_review ─approve──▶ approved ─publish──▶ published
   │                    │                                         │
   │◀──request_changes──┘                               ──archive──▶ archived
   │
(author edits draft; can resubmit)
```

**Content ownership rules in this flow:**
- Author can only submit/edit their own tutorials
- Editor can edit any tutorial in `in_review` state
- Admin can edit any tutorial in any state
- Published tutorials cannot be edited directly — author must unpublish first (admin action)

### 20.2 In-App Notifications

Workflow state changes emit WebSocket notifications to relevant users:

| Event | Notified parties |
|---|---|
| Author submits | All editors + admins |
| Editor requests changes | Tutorial author |
| Editor approves | All admins |
| Admin publishes | Tutorial author |
| Admin requests changes on approved | Tutorial author |
| Admin force-releases lock | Lock holder |

Notifications stored in `notifications` collection (simple `{ user_id, message, read, created_at }`) and delivered via `WSS /ws/notifications?token=JWT`.

---

## 21. API Design

### 21.1 Conventions

- Base path: `/api/v1/`
- Auth: `Authorization: Bearer {access_token}` for protected routes
- Public routes (no auth): `GET /tutorials/by-slug/*`, `GET /search`, `GET /settings/theme`
- Response: `{ "data": ..., "meta": {} }`
- Error: `{ "error": { "code": "string", "message": "string" } }`
- Pagination: `?page=1&per_page=20`

### 21.2 All Endpoints

```
── AUTH ──────────────────────────────────────────────────────────
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout
GET    /api/v1/auth/me

── TUTORIALS ─────────────────────────────────────────────────────
GET    /api/v1/tutorials                        (auth: editor/admin)
POST   /api/v1/tutorials                        (auth: author+)
GET    /api/v1/tutorials/{id}                   (auth: owner/editor/admin)
GET    /api/v1/tutorials/by-slug/{slug}         (public — returns published_version_id page_tree)
PUT    /api/v1/tutorials/{id}                   (auth: owner/editor/admin)
DELETE /api/v1/tutorials/{id}                   (auth: admin)

── PAGE TREE ─────────────────────────────────────────────────────
GET    /api/v1/tutorials/{id}/page-tree         (auth: lock holder)
PUT    /api/v1/tutorials/{id}/page-tree         (auth: lock holder — creates autosave)

── WORKFLOW ──────────────────────────────────────────────────────
POST   /api/v1/tutorials/{id}/submit            (auth: author — own tutorial)
POST   /api/v1/tutorials/{id}/request-changes   (auth: editor/admin)
POST   /api/v1/tutorials/{id}/approve           (auth: editor/admin)
POST   /api/v1/tutorials/{id}/publish           (auth: admin)
POST   /api/v1/tutorials/{id}/unpublish         (auth: admin)
POST   /api/v1/tutorials/{id}/archive           (auth: admin)
POST   /api/v1/tutorials/{id}/rollback          (auth: owner/editor/admin)

── VERSIONS ──────────────────────────────────────────────────────
GET    /api/v1/tutorials/{id}/versions
GET    /api/v1/tutorials/{id}/versions/{vid}
POST   /api/v1/tutorials/{id}/versions/{vid}/restore
GET    /api/v1/tutorials/{id}/versions/compare?v1=&v2=

── LOCKS ─────────────────────────────────────────────────────────
GET    /api/v1/tutorials/{id}/lock
POST   /api/v1/tutorials/{id}/lock/acquire
PUT    /api/v1/tutorials/{id}/lock/heartbeat
DELETE /api/v1/tutorials/{id}/lock/release
DELETE /api/v1/admin/locks/{tutorial_id}
GET    /api/v1/admin/locks

── ASSETS ────────────────────────────────────────────────────────
GET    /api/v1/assets
POST   /api/v1/assets                           (multipart upload)
GET    /api/v1/assets/{id}
DELETE /api/v1/assets/{id}

── SEARCH ────────────────────────────────────────────────────────
GET    /api/v1/search?q=&category=&tags=&page=&per_page=  (public)

── USERS ─────────────────────────────────────────────────────────
GET    /api/v1/users                            (auth: admin)
POST   /api/v1/users                            (auth: admin)
GET    /api/v1/users/{id}                       (auth: admin)
PUT    /api/v1/users/{id}                       (auth: admin)
DELETE /api/v1/users/{id}                       (auth: admin)

── PROGRESS ──────────────────────────────────────────────────────
GET    /api/v1/progress                         (auth: any logged-in)
GET    /api/v1/progress/{tutorial_id}           (auth: any logged-in)
PUT    /api/v1/progress/{tutorial_id}           (auth: any logged-in)
POST   /api/v1/progress/{tutorial_id}/quiz      (auth: any logged-in)

── ANALYTICS ─────────────────────────────────────────────────────
POST   /api/v1/analytics/events                 (public — anonymous session_id)
GET    /api/v1/analytics/{tutorial_id}          (auth: author/editor/admin)

── MQTT ──────────────────────────────────────────────────────────
GET    /api/v1/mqtt/brokers                     (auth: any logged-in)
POST   /api/v1/mqtt/brokers                     (auth: admin)
PUT    /api/v1/mqtt/brokers/{id}                (auth: admin)
DELETE /api/v1/mqtt/brokers/{id}                (auth: admin)
GET    /api/v1/mqtt/latest?broker_id=&topic=    (public)
POST   /api/v1/mqtt/test                        (auth: admin)

── SETTINGS ──────────────────────────────────────────────────────
GET    /api/v1/settings/theme                   (public)
GET    /api/v1/settings                         (auth: admin)
PUT    /api/v1/settings                         (auth: admin)

── HEALTH ────────────────────────────────────────────────────────
GET    /api/v1/health                           (public)

── WEBSOCKETS ────────────────────────────────────────────────────
WSS    /ws/mqtt?broker_id=&topic=&token=        (public topics: no token required)
WSS    /ws/notifications?token=                 (auth required)
```

---

## 22. Security

### 22.1 Authentication

- JWT access tokens: 60-minute expiry, stored in Pinia memory (never localStorage)
- Refresh tokens: 7-day expiry, `HttpOnly SameSite=Strict Secure` cookie
- bcrypt cost factor 12
- Rate limiting on `/api/v1/auth/login`: 5 attempts/minute/IP (Redis counter)

### 22.2 Authorisation Rules

| Resource | Rule |
|---|---|
| Published tutorial (read) | Public — no auth |
| Published tutorial page_tree | Public — returns `published_version_id` tree only |
| Draft page_tree | Auth required; must be lock holder OR editor/admin |
| Tutorial create | Author, editor, admin |
| Tutorial edit (metadata) | Owner, editor, admin |
| Tutorial page_tree write | Lock holder only |
| Tutorial submit | Owner only |
| Tutorial approve | Editor, admin |
| Tutorial publish | Admin only |
| Force-release lock | Admin only |
| User management | Admin only |
| Platform settings | Admin only |
| Analytics read | Tutorial author (own), editor, admin |
| Quiz submit | Any authenticated user |

### 22.3 MQTT Security

- External broker passwords encrypted at rest with Fernet (symmetric encryption key in `.env`)
- Password field write-only in all API responses — never returned
- Internal Mosquitto: authentication configured via `mosquitto_passwd` — credentials not stored in MongoDB
- WebSocket MQTT connections for public tutorials: no JWT required for read-only MQTT data (widget shows live data to anonymous visitors)
- WebSocket MQTT connections for authenticated users: JWT validated on connect

### 22.4 HTML Embed Sandbox

```html
<!-- html_embed component renders: -->
<iframe
  sandbox="allow-scripts"
  srcdoc="{escaped_html_content}"
  style="width:100%; height:100%; border:none;"
/>
```

`allow-same-origin` deliberately omitted — prevents iframe from accessing parent frame's cookies, localStorage, or DOM.

### 22.5 Content Security Policy

```
Content-Security-Policy:
  default-src 'self';
  script-src  'self' 'unsafe-inline' cdn.jsdelivr.net cdnjs.cloudflare.com
              unpkg.com cdn.plot.ly;
  frame-src   falstad.com phet.colorado.edu wokwi.com www.youtube.com
              player.vimeo.com;
  img-src     'self' data: blob:;
  connect-src 'self' wss: ws:;
```

---

## 23. Analytics Design

### 23.1 Event Collection

Analytics events batched client-side in `analyticsStore` and sent every 30 seconds or on page exit:

```
POST /api/v1/analytics/events
Body: [
  { tutorial_id, user_id (null if anon), session_id, event_type, timestamp, data },
  ...
]
```

### 23.2 Aggregated Stats (Creator Dashboard)

Computed on-demand from `analytics_events` (cached in Redis for 1 hour):

| Metric | Computation |
|---|---|
| Total views | Count distinct `session_id` WHERE event_type='view' |
| Unique visitors | Count distinct `user_id` (non-null) + anonymous sessions |
| Completion rate | % sessions with `scroll` event read_percentage ≥ 90 |
| Drop-off histogram | Distribution of `exit` event read_percentage values |
| Avg time on page | Mean `time_on_page_seconds` from `exit` events |
| Quiz pass rate | (passes / attempts) × 100 per quiz_block_id |
| Popular components | Count `component_click` events grouped by component_id |

---

## 24. Simulation Architecture

### 24.1 v1.0 — Iframe Embed Strategy

| Component | Embed Source |
|---|---|
| `sim_electronics` | Falstad Circuit Simulator |
| `sim_physics` | PhET Interactive Simulations |
| `sim_embedded` | Wokwi |
| `sim_signal` | Custom (Highcharts + DSP.js — no external dependency) |
| `sim_weather` | Custom (Vue + Highcharts — no external dependency) |
| `sim_control` | JSXGraph (CDN) |

CDN loads are acceptable per confirmed decision Q7. External simulation iframes require CSP `frame-src` whitelist (see Section 22.5).

### 24.2 v2.0+ Native Simulation Roadmap

| Phase | Component | Engine |
|---|---|---|
| v2.0 | Native electronics | Custom schematic renderer (SVG + reactive circuit solver) |
| v2.1 | Native physics | Matter.js 2D physics |
| v2.2 | Native signal | Web Audio API + custom DSP |
| v3.0 | AI-assisted | LLM generates simulation config from author description |

---

## 25. Deployment Architecture

### 25.1 Docker Compose (Primary)

Five services, one per container:

```yaml
# docker-compose.yml

services:

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - techlearn_assets:/var/techlearn/assets:ro
      - techlearn_videos:/var/techlearn/videos:ro
      - ./frontend/dist:/usr/share/nginx/html:ro
    depends_on: [fastapi]

  fastapi:
    build: ./backend
    expose: ["8000"]
    environment:
      - MONGO_URI=mongodb://mongodb:27017/techlearn
      - REDIS_URL=redis://redis:6379
      - MQTT_INTERNAL_URL=mqtt://mosquitto:1883
      - SECRET_KEY=${SECRET_KEY}
      - FERNET_KEY=${FERNET_KEY}
    volumes:
      - techlearn_assets:/var/techlearn/assets
      - techlearn_videos:/var/techlearn/videos
    depends_on: [mongodb, redis, mosquitto]

  mongodb:
    image: mongo:7
    expose: ["27017"]
    volumes:
      - mongodb_data:/data/db
    command: --wiredTigerCacheSizeGB 1

  redis:
    image: redis:7-alpine
    expose: ["6379"]
    command: redis-server --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data

  mosquitto:
    image: eclipse-mosquitto:2
    expose: ["1883", "9001"]
    volumes:
      - ./mosquitto/mosquitto.conf:/mosquitto/config/mosquitto.conf:ro
      - ./mosquitto/passwd:/mosquitto/config/passwd:ro
      - mosquitto_data:/mosquitto/data

volumes:
  mongodb_data:
  redis_data:
  mosquitto_data:
  techlearn_assets:
  techlearn_videos:
```

### 25.2 nginx Configuration

```nginx
server {
    listen 80;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    ssl_certificate     /etc/nginx/ssl/cert.pem;
    ssl_certificate_key /etc/nginx/ssl/key.pem;

    # Vue SPA
    location / {
        root  /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
        add_header Cache-Control "no-cache";
    }

    # Hashed static assets (Vite build)
    location ~* \.(js|css|woff2)$ {
        root    /usr/share/nginx/html;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # FastAPI REST
    location /api/ {
        proxy_pass         http://fastapi:8000;
        proxy_set_header   Host $host;
        proxy_set_header   X-Real-IP $remote_addr;
        proxy_read_timeout 60s;
        client_max_body_size 2G;   # allow large video uploads
    }

    # WebSockets (MQTT + notifications)
    location /ws/ {
        proxy_pass          http://fastapi:8000;
        proxy_http_version  1.1;
        proxy_set_header    Upgrade    $http_upgrade;
        proxy_set_header    Connection "Upgrade";
        proxy_read_timeout  3600s;
    }

    # MQTT WebSocket (Mosquitto direct — for Paho MQTT.js)
    location /ws/mqtt-broker/ {
        proxy_pass          http://mosquitto:9001/;
        proxy_http_version  1.1;
        proxy_set_header    Upgrade    $http_upgrade;
        proxy_set_header    Connection "Upgrade";
        proxy_read_timeout  3600s;
    }

    # Assets (served directly, no FastAPI)
    location /assets/ {
        alias   /var/techlearn/assets/;
        expires 30d;
    }

    location /videos/ {
        alias         /var/techlearn/videos/transcoded/;
        expires       7d;
        add_header    Accept-Ranges bytes;
    }
}
```

### 25.3 Bare-Metal Systemd (Alternate)

For organisations preferring direct server installation without Docker:

```ini
# /etc/systemd/system/techlearn-api.service
[Unit]
Description=TechLearn FastAPI Backend
After=network.target mongod.service redis.service mosquitto.service

[Service]
User=techlearn
WorkingDirectory=/opt/techlearn/backend
EnvironmentFile=/opt/techlearn/.env
ExecStart=/opt/techlearn/venv/bin/uvicorn main:app \
          --host 127.0.0.1 --port 8000 --workers 4
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

Additional services documented: `mongod.service`, `redis.service`, `mosquitto.service`, `nginx.service`. Full setup script provided at `scripts/install-bare-metal.sh`.

### 25.4 Minimum Hardware Requirements

| Spec | Minimum | Recommended |
|---|---|---|
| CPU | 2 cores | 4 cores |
| RAM | 4 GB | 8 GB |
| Storage | 100 GB SSD | 2 TB (video) + 100 GB SSD (OS/DB) |
| OS | Ubuntu 22.04 LTS | Ubuntu 22.04 LTS |
| Docker | 24+ | 24+ |

---

## 26. Scalability Plan

### 26.1 Single Server (v1.0 — 10,000 tutorials, ~500 concurrent users)

- 4 uvicorn workers
- MongoDB single node, wiredTiger cache 1GB
- Redis 256MB, LRU eviction
- nginx serving all static assets and videos directly (not FastAPI)

### 26.2 Scale-Out Path (v2.0+)

| Bottleneck | Solution |
|---|---|
| FastAPI CPU | Increase uvicorn workers; later: multiple containers behind nginx upstream |
| MongoDB reads | Add read replica; expand Redis TTL and cache coverage |
| Video storage | Move to NFS mount or MinIO (same nginx proxy pattern) |
| MQTT fan-out | Already Redis pub/sub — scales with Redis |
| Full-text search | Migrate to MongoDB Atlas Search or Elasticsearch if corpus exceeds 100K tutorials |
| FFmpeg transcoding | Move to dedicated worker container with GPU passthrough |

---

## 27. MVP Scope

### Must-Have for MVP (in priority order)

- [ ] User auth (JWT, roles, registration)
- [ ] Tutorial CRUD, slug, metadata, categories, tags
- [ ] Page builder canvas (GridStack.js + Interact.js, 12-col grid)
- [ ] Core components: hero, heading, paragraph, image, video (both sources), code_block, quiz
- [ ] Global theme system (admin-configured CSS variables)
- [ ] MQTT widgets: mqtt_chart, mqtt_value (both internal and external brokers)
- [ ] Broker management (admin UI)
- [ ] MQTT bridge configuration (Mosquitto bridged to external)
- [ ] Publishing workflow (draft → in_review → approved → published)
- [ ] Hard editing lock (Redis, heartbeat, admin force-release)
- [ ] Version history (autosave + manual + restore)
- [ ] Tutorial viewer with progress tracking (localStorage for anon, DB for authed)
- [ ] Quiz component with login gate
- [ ] Asset upload (images + video upload + external video embed)
- [ ] FFmpeg transcoding pipeline
- [ ] Full-text search (MongoDB `$text` index)
- [ ] In-app workflow notifications (WebSocket)

### Explicitly Excluded from MVP

- Simulation components (electronics, physics, embedded)
- 3D model viewer
- Interactive maps
- Interactivity engine (rules/triggers)
- Analytics dashboard (events collected but not yet visualised)
- SEO/OpenGraph metadata
- Poll component
- Timeline, accordion, tabs components
- Mermaid, KaTeX, HTML embed components

---

## 28. Implementation Phases

### Phase 1 — Foundation (Months 1–3)
Project scaffolding (Docker Compose, FastAPI, Vue 3, MongoDB, Redis, nginx, Mosquitto). User authentication, roles, JWT. Platform settings and global theme API. Tutorial CRUD, slug system, metadata. Asset upload pipeline (images + Pillow optimisation). Full-text search index setup.

### Phase 2 — Core Builder (Months 4–6)
GridStack.js + Interact.js canvas. Component palette, layers panel, property sidebar. Core component library (all Section 10.1 content components). Undo/redo, autosave, manual save. Hard editing lock system (acquire, heartbeat, release, force-release). Versioning (autosave, manual, restore, compare). Publishing workflow state machine. In-app workflow notifications (WebSocket).

### Phase 3 — Video & MQTT (Months 7–8)
Video component (self-hosted + external embed). FFmpeg transcoding pipeline and status polling. MQTT bridge configuration (Mosquitto → external brokers). FastAPI aiomqtt service + Redis pub/sub. WebSocket hub. MQTT widget components (chart, value, gauge). Broker management admin UI. MQTT widget no-code sidebar configuration.

### Phase 4 — Viewer, Progress & Search (Month 9)
Tutorial viewer with responsive mobile reflow. Progress tracking (localStorage + DB). Quiz component with login gate. Full-text search UI (catalogue + search results page). Anonymous visitor experience (public reading, localStorage progress, quiz login prompt).

### Phase 5 — Advanced Components & Analytics (Months 10–11)
Simulation components (all iframe embeds). Mermaid, KaTeX, HTML embed, code block. Interactivity engine (rules, triggers, actions). Poll, accordion, tabs, timeline components. 3D viewer (Three.js). Interactive map (Leaflet.js). Analytics event pipeline + creator dashboard charts.

### Phase 6 — Hardening & Delivery (Month 12)
Performance profiling (query optimisation, Redis cache coverage review). Security audit (CSP, auth edge cases, MQTT credential handling). Full acceptance criteria verification. Docker Compose documentation and bare-metal systemd scripts. Developer handover documentation.

---

## 29. Future Roadmap — AI Integration

### 29.1 Architecture Hooks Built in from v1.0

- Page tree is structured JSON → LLM can generate valid component trees directly
- `ComponentSchema` per type is machine-readable → AI knows valid `props` vocabulary
- `search_text` extraction already indexes all component content → usable as RAG context

### 29.2 Planned AI Features (v3.0)

| Feature | Approach |
|---|---|
| Generate hero from title | LLM prompt → `hero` component JSON |
| Generate quiz from page content | LLM reads `search_text` → generates `quiz` JSON |
| Generate Mermaid diagram | LLM prompt → `mermaid` diagram_source |
| Generate code example | LLM → `code_block` JSON |
| Suggest MQTT chart config | LLM reads topic context → suggests thresholds, chart type |
| Generate tutorial section | LLM → array of component blocks inserted into page tree |
| Explain component to learner | LLM reads component props → generates explanation tooltip |

Infrastructure: Ollama for self-hosted LLM. AI-generated blocks flagged `ai_generated: true` in props for editorial review.

---

## 30. Risks & Technical Challenges

| Risk | Impact | Mitigation |
|---|---|---|
| GridStack + Interact.js drag conflicts | High | Disable builder on mobile viewports; thorough browser testing in Phase 2 |
| FFmpeg memory/CPU on low-spec server | High | Process one video at a time; queue-based ThreadPoolExecutor; document hardware minimums |
| Video storage at scale | High | Admin-configurable size cap; storage dashboard in admin UI; clear docs on storage growth |
| MQTT bridge deduplication | Medium | Redis SET NX dedup key with 5s TTL (see Section 12.3) |
| Lock heartbeat failure (network drop) | Medium | 30-min TTL auto-releases; admin force-release as backstop; unsaved work warning |
| MongoDB `$text` index at 10K+ tutorials | Medium | Weights configured; test query performance; plan Elasticsearch migration path if needed |
| iframe simulation CSP conflicts | Medium | Whitelist specific domains; test each simulation source thoroughly |
| Page tree JSON growth in versions | Low | Autosave retention policy (20 max); compression optional in v2 |
| Anonymous analytics attribution | Low | session_id (UUID in sessionStorage) links events without identity |
| WebSocket connection limit | Medium | Redis pub/sub fan-out handles scale; test 500 concurrent connections in Phase 6 |

---

## 31. Acceptance Criteria

| # | Criterion |
|---|---|
| AC-01 | Published tutorials render correctly without login for anonymous visitors |
| AC-02 | Anonymous visitor progress stored in localStorage; survives page navigation; cleared on browser clear |
| AC-03 | Anonymous visitor clicking quiz submit sees "Log in to participate" prompt — not an error |
| AC-04 | Authenticated user progress persists to DB and resumes from last block on return visit |
| AC-05 | Builder acquires Redis lock on open; second opener sees "Locked by X" modal and cannot access canvas |
| AC-06 | Builder heartbeat extends lock TTL every 5 minutes while editor is active |
| AC-07 | Lock auto-releases after 30 minutes of inactivity (no heartbeat) |
| AC-08 | Only admin can force-release a lock; force-release sends in-app notification to evicted editor |
| AC-09 | All page content stored as JSON tree in MongoDB — no HTML stored at any point |
| AC-10 | Global theme CSS variables applied platform-wide; no per-component colour/font overrides available to authors |
| AC-11 | Full-text search returns results within 500ms across title, description, tags, and all component text |
| AC-12 | MQTT widget shows last Redis-cached value on page load; live updates arrive within 2s via WebSocket |
| AC-13 | Both internal Mosquitto and external broker widgets functional in v1.0 |
| AC-14 | Internal Mosquitto successfully bridges topics from configured external brokers |
| AC-15 | MQTT deduplication prevents double fan-out when both bridge and direct paths deliver the same message |
| AC-16 | Video upload (self-hosted) triggers FFmpeg transcoding to MP4/H.264 in background; author notified on completion |
| AC-17 | Video upload rejected if file size exceeds admin-configured limit |
| AC-18 | External video URLs (YouTube, Vimeo) embed correctly via `<iframe>` in viewer |
| AC-19 | Publishing workflow enforces Author → Editor → Admin sequence; no role can skip a step |
| AC-20 | Editors and admins can edit any tutorial regardless of author; authors can only edit their own |
| AC-21 | Version restore creates a new version without deleting history |
| AC-22 | Version compare returns structured diff (added/modified/removed blocks) |
| AC-23 | Workflow state changes deliver in-app WebSocket notifications to relevant parties |
| AC-24 | Simulation iframe components render within `sandbox="allow-scripts"` attribute |
| AC-25 | HTML embed component renders within `sandbox="allow-scripts"` (no `allow-same-origin`) |
| AC-26 | Docker Compose `docker compose up` brings up all five services and platform is accessible on port 443 |
| AC-27 | Bare-metal systemd installation script successfully deploys platform on Ubuntu 22.04 |
| AC-28 | MQTT broker passwords never returned by any API endpoint (write-only fields) |
| AC-29 | All API endpoints enforce role-based access; unauthorised requests return 403 |
| AC-30 | Mobile viewer reflows all blocks to single-column layout at < 768px viewport |

---

*End of Engineering Specification v2.0 — Final*
