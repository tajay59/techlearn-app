# Engineering Specification

**Project:** TechLearn — Self-Hosted Interactive Engineering Learning Platform
**Document Type:** Engineering Specification (EngSpec)
**Version:** 1.0
**Status:** Draft — Awaiting Clarification (see Section 20)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Problem Statement](#2-problem-statement)
3. [Goals & Success Metrics](#3-goals--success-metrics)
4. [User Personas](#4-user-personas)
5. [System Architecture](#5-system-architecture)
6. [Frontend Architecture](#6-frontend-architecture)
7. [Backend Architecture](#7-backend-architecture)
8. [Page Builder — Component Architecture](#8-page-builder--component-architecture)
9. [Component Library](#9-component-library)
10. [Interactivity Engine](#10-interactivity-engine)
11. [MQTT Architecture](#11-mqtt-architecture)
12. [Database Schemas — MongoDB](#12-database-schemas--mongodb)
13. [State Management](#13-state-management)
14. [Storage Architecture](#14-storage-architecture)
15. [Versioning Strategy](#15-versioning-strategy)
16. [Publishing Workflow](#16-publishing-workflow)
17. [API Design](#17-api-design)
18. [Security](#18-security)
19. [Analytics Design](#19-analytics-design)
20. [Simulation Architecture](#20-simulation-architecture)
21. [Deployment Architecture](#21-deployment-architecture)
22. [Scalability Plan](#22-scalability-plan)
23. [MVP Scope](#23-mvp-scope)
24. [Implementation Phases](#24-implementation-phases)
25. [Future Roadmap — AI Integration](#25-future-roadmap--ai-integration)
26. [Risks & Technical Challenges](#26-risks--technical-challenges)
27. [Acceptance Criteria](#27-acceptance-criteria)
28. [Open Questions — Clarification Required](#28-open-questions--clarification-required)

---

## 1. Executive Summary

TechLearn is a self-hosted, full-stack interactive learning platform purpose-built for electronics, engineering, science, and coding education. It combines a visual drag-and-drop page builder (in the spirit of Webflow) with a structured CMS publishing workflow (WordPress-like), block-based nested content (Notion-like), learner progress tracking (Moodle-like), live telemetry visualisation (Grafana-like), and support for technical/scientific content including executable code, mathematical equations, Mermaid diagrams, and domain-specific simulations (Jupyter-like).

The platform is designed to be entirely self-hosted on Linux, storing all assets locally, with no external cloud dependencies at runtime. It targets an expected scale of ~10,000 tutorials.

---

## 2. Problem Statement

Existing platforms force a choice between:

- **Rich publishing** (WordPress, Ghost) — no live data, no simulations, no technical components
- **Technical notebooks** (Jupyter, Observable) — poor authoring UX, no CMS, no learner tracking
- **Learning management systems** (Moodle, Canvas) — rigid structure, not suited to technical/engineering content
- **Visual builders** (Webflow, Framer) — no MQTT, no telemetry, no simulation, not self-hosted

No single platform allows an engineering educator to visually build an interactive tutorial that embeds a live MQTT sensor feed, a circuit simulation, a syntax-highlighted code block, and a quiz — without writing code — while also managing a publishing workflow, tracking learner progress, and storing everything on their own infrastructure.

TechLearn solves this.

---

## 3. Goals & Success Metrics

### Primary Goals

| Goal | Metric |
|---|---|
| Authors can build a complete tutorial without writing code | ≥ 90% of component config reachable via sidebar, zero scripting required |
| Live MQTT data visible in a widget within 2 seconds of publish | Latency from broker message to widget update < 2s |
| Tutorials load fast | Page load time < 2s on localhost; < 4s on LAN |
| Platform handles target scale | 10,000 tutorials without query degradation |
| Learner progress persists across sessions | Resume reading restores scroll position ± 1 section |
| Publishing workflow enforced | No content bypasses Author → Editor → Admin → Publish chain |

---

## 4. User Personas

### 4.1 Admin
Manages the platform instance. Configures MQTT brokers, approves content for publication, manages users and roles, monitors analytics, manages storage.

### 4.2 Author
Creates tutorials. Uses the visual page builder. Does not publish — submits for review. Can save drafts, view version history, restore snapshots.

### 4.3 Editor
Reviews submitted tutorials. Can comment, request changes, approve for admin sign-off. Cannot directly publish.

### 4.4 Viewer / Student
Consumes published tutorials. Progress is tracked (read percentage). Can take quizzes and submit polls. Cannot create or edit content.

---

## 5. System Architecture

### 5.1 High-Level Overview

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
│  └──────┬────────────────────┬───────────────────┬───────────────────┬─┘    │
│         │                    │                   │                   │       │
│  ┌──────▼──────┐   ┌─────────▼──────┐   ┌───────▼──────┐  ┌────────▼────┐  │
│  │  MongoDB    │   │  Redis         │   │  Mosquitto   │  │  Local      │  │
│  │  (content,  │   │  (cache, MQTT  │   │  MQTT broker │  │  Storage    │  │
│  │   users,    │   │   fan-out,     │   │  (internal)  │  │  (assets,   │  │
│  │   analytics)│   │   sessions)    │   │              │  │   media)    │  │
│  └─────────────┘   └────────────────┘   └──────────────┘  └─────────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
         │  External MQTT brokers (ws://)
         ▼
Field sensors / IoT devices / AWS stations
```

### 5.2 Request Flow — Tutorial View

```
Browser
  │  GET /tutorial/{slug}
  ▼
nginx (serves Vue SPA)
  │  SPA fetches: GET /api/tutorials/{slug}
  ▼
FastAPI
  │  Check Redis cache → hit: return JSON
  │                    → miss: query MongoDB, cache, return
  ▼
Vue SPA renders JSON page tree
  │
  ├── Static blocks rendered immediately
  └── MQTT widgets → open WSS → FastAPI WebSocket hub
                               → subscribes to Redis pub/sub
                               → forwards messages to widget
```

---

## 6. Frontend Architecture

### 6.1 Technology

| Layer | Library | Purpose |
|---|---|---|
| Framework | Vue 3 (Composition API) | Reactive UI |
| UI components | PrimeVue | Forms, tables, dialogs, toasts |
| Styling | Tailwind CSS | Utility-first layout |
| State | Pinia | Global stores |
| Routing | Vue Router 4 | SPA navigation |
| Drag-and-drop | Interact.js + GridStack.js | Page builder canvas |
| Charts | Highcharts | All chart types in widgets |
| MQTT | Paho MQTT.js (WSS) | Live data in viewer |
| Math | KaTeX or MathJax | Equation rendering |
| Code highlighting | Prism.js or Shiki | Syntax-highlighted code blocks |
| Diagrams | Mermaid.js | Mermaid diagram rendering |
| 3D | Three.js | 3D model viewer component |
| Maps | Leaflet.js | Interactive map component |

### 6.2 Application Modes

The Vue SPA has two distinct modes with separate layouts:

**Builder Mode** (`/builder/:tutorialId`)
- Full-screen canvas with GridStack.js grid
- Left panel: component palette + layers tree
- Right panel: property editor sidebar
- Top bar: undo/redo, preview, save draft, submit for review
- Interact.js handles drag-resize on each component

**Viewer Mode** (`/tutorial/:slug`)
- Clean reading layout, no editing controls
- Progress tracking (IntersectionObserver)
- MQTT widgets subscribe via WSS
- Quiz and poll interaction

### 6.3 Routing Structure

```
/                           → Landing / tutorial catalogue
/tutorial/:slug             → Tutorial viewer
/builder/:tutorialId        → Page builder (author/editor/admin)
/builder/new                → New tutorial setup
/dashboard                  → Author/editor dashboard
/admin                      → Admin panel
/admin/users                → User management
/admin/analytics            → Analytics dashboard
/admin/assets               → Media library
/admin/mqtt                 → MQTT broker configuration
/login                      → Authentication
/profile                    → Learner profile + progress
```

### 6.4 Pinia Store Domains

| Store | Responsibility |
|---|---|
| `authStore` | Current user, JWT, role, permissions |
| `builderStore` | Page tree (JSON), selected component, undo/redo stack, dirty flag |
| `tutorialStore` | Current tutorial metadata, version, publish status |
| `mqttStore` | Active MQTT connections, topic→data map, connection status |
| `progressStore` | Learner read progress per tutorial |
| `analyticsStore` | View events queue (batched to API) |
| `assetStore` | Media library state, upload progress |
| `notificationStore` | Toast queue |

### 6.5 Responsive Behaviour

The page builder targets **desktop authoring** only. Published viewer pages use a single responsive reflow strategy:

- Grid components are assigned a `display_order` integer
- On viewport < 768px: all components stack vertically in `display_order` sequence
- No separate mobile canvas, no mobile-specific layouts in v1.0
- Authors preview mobile layout via the Preview mode toggle (simulated narrow viewport)

---

## 7. Backend Architecture

### 7.1 FastAPI Application Structure

```
backend/
├── main.py                      ← FastAPI app, lifespan, router registration
├── config.py                    ← pydantic-settings, reads .env
├── dependencies.py              ← Auth dependencies, DB/cache injection
│
├── routers/
│   ├── auth.py                  ← POST /api/auth/login, /refresh, /logout
│   ├── tutorials.py             ← CRUD /api/tutorials
│   ├── pages.py                 ← GET/PUT /api/pages/{id} (JSON tree)
│   ├── versions.py              ← /api/tutorials/{id}/versions
│   ├── assets.py                ← /api/assets (upload, list, delete)
│   ├── users.py                 ← /api/users (admin)
│   ├── progress.py              ← GET/PUT /api/progress
│   ├── analytics.py             ← POST /api/analytics/events (batch)
│   ├── mqtt_config.py           ← /api/mqtt/brokers (admin)
│   ├── publishing.py            ← /api/tutorials/{id}/submit, /approve, /publish
│   └── health.py                ← GET /api/health
│
├── websockets/
│   ├── hub.py                   ← WebSocket connection manager
│   └── mqtt_bridge.py           ← MQTT → Redis pub/sub → WebSocket fan-out
│
├── services/
│   ├── mqtt_service.py          ← aiomqtt subscriber, Redis publisher
│   ├── cache_service.py         ← Redis read-through helpers
│   ├── version_service.py       ← Snapshot creation, diff, restore
│   ├── publishing_service.py    ← Workflow state machine
│   ├── asset_service.py         ← File storage, image optimisation (Pillow)
│   └── analytics_service.py     ← Event ingestion, aggregation
│
├── models/                      ← Pydantic v2 request/response models
├── db/
│   ├── mongodb.py               ← Motor async client, collection refs
│   └── redis.py                 ← redis-py async client
└── utils/
    ├── slug.py                  ← Slug generation + uniqueness check
    └── jwt.py                   ← Token creation / verification
```

### 7.2 WebSocket Architecture

```
Frontend widget (MQTT subscriber)
  │  WSS /ws/mqtt?topic=weather/temp&broker_id=1
  ▼
FastAPI WebSocket endpoint
  │  Authenticate user (JWT in query param or cookie)
  │  Add to ConnectionManager (topic → set of WebSocket connections)
  ▼
Redis pub/sub channel:  mqtt:{broker_id}:{topic}
  ▲
FastAPI MQTT bridge (aiomqtt)
  │  Subscribed to external MQTT broker
  │  On message: PUBLISH to Redis channel
  │  Redis → all subscribed WebSocket connections
  │  WebSocket → frontend widget → Highcharts update
```

---

## 8. Page Builder — Component Architecture

### 8.1 Page Tree Data Model

All page content is stored as a JSON tree — never as HTML. Each node is a component block.

```json
{
  "version": "1.0",
  "layout": [
    {
      "id": "block_001",
      "type": "hero",
      "grid": { "x": 0, "y": 0, "w": 12, "h": 4 },
      "display_order": 0,
      "props": {
        "title": "Weather Station Calibration",
        "subtitle": "A step-by-step guide",
        "background_color": "#1a1a2e",
        "text_color": "#ffffff"
      },
      "children": []
    },
    {
      "id": "block_002",
      "type": "mqtt_chart",
      "grid": { "x": 0, "y": 4, "w": 6, "h": 5 },
      "display_order": 1,
      "props": {
        "broker_id": "broker_abc123",
        "topic": "weather/temp",
        "qos": 1,
        "chart_type": "line",
        "window_seconds": 60,
        "y_label": "Temperature (°C)",
        "thresholds": [
          { "value": 30, "color": "#ff4444", "label": "High" }
        ]
      },
      "children": []
    }
  ]
}
```

### 8.2 Grid System

- **GridStack.js** drives the builder canvas
- 12-column grid, variable row height (default 50px per row unit)
- Each component occupies `{ x, y, w, h }` grid coordinates
- Dragging and resizing updates the component's `grid` object in `builderStore`
- Nesting: container components (tabs, accordions, cards) hold `children[]` arrays of additional component blocks
- Maximum nesting depth: 3 levels

### 8.3 Builder Canvas — Operational Modes

| Mode | Description |
|---|---|
| Edit | Components draggable, resizable, selectable; sidebar shows properties |
| Preview | Read-only render of the page as a learner would see it; MQTT widgets connect live |
| Mobile Preview | Same as Preview but viewport forced to 375px width |

### 8.4 Undo / Redo

- Pinia `builderStore` maintains an `undoStack: PageTree[]` and `redoStack: PageTree[]`
- Maximum stack depth: 50 states
- Every structural change (add, delete, move, resize, property edit) pushes a deep-cloned state onto `undoStack`
- `Ctrl+Z` / `Ctrl+Shift+Z` trigger undo/redo
- Autosave fires 3 seconds after the last change (debounced) — saves a draft snapshot to DB

### 8.5 Layers Panel

- `QTreeView`-style panel in the left sidebar (Vue recursive component)
- Shows all blocks in the current page tree with nesting
- Click a layer item → selects that component on the canvas
- Drag layers to reorder `display_order` (does not affect grid position)
- Toggle visibility (preview-only hide, not deleted)

### 8.6 Property Sidebar

- Renders dynamically based on the selected component's `type`
- Each component type has a registered `PropertySchema` — a JSON definition of its configurable fields
- `PropertySchema` drives the sidebar form: PrimeVue InputText, Dropdown, ColorPicker, InputNumber, Toggle, etc.
- No custom code entry for basic configuration
- Advanced users: optional raw JSON editor for the entire component `props` object

---

## 9. Component Library

All components listed below must be implemented as Vue SFC files in `src/components/blocks/`. Each has a corresponding `PropertySchema` and a grid default `{ w, h }`.

### 9.1 Content Components

| Component Type | Key Props | Grid Default |
|---|---|---|
| `hero` | title, subtitle, background (color/image), CTA button | 12×4 |
| `heading` | text, level (h1–h6), alignment, color | 12×1 |
| `paragraph` | text (rich text), font size, alignment | 12×2 |
| `image` | asset_id, alt text, fit (cover/contain), caption | 6×4 |
| `video` | source (local asset or URL), autoplay, controls, caption | 8×5 |
| `table` | column definitions, row data (JSON), pagination, sorting | 12×4 |
| `pdf_viewer` | asset_id, page, zoom | 8×6 |
| `download` | asset_id, label, file description | 4×1 |

### 9.2 Engineering / Telemetry Components

| Component Type | Key Props | Grid Default |
|---|---|---|
| `mqtt_chart` | broker_id, topic, qos, chart_type, window_seconds, thresholds | 6×5 |
| `mqtt_value` | broker_id, topic, label, unit, decimal_places, thresholds | 3×2 |
| `mqtt_gauge` | broker_id, topic, min, max, label, unit, color_zones | 3×3 |
| `sensor_feed` | broker_id, topics[], refresh_interval, display_mode | 6×4 |
| `telemetry_dashboard` | broker_id, layout[] (nested widgets) | 12×8 |
| `highcharts_static` | chart_config (Highcharts JSON), data_source | 6×5 |

### 9.3 Technical Components

| Component Type | Key Props | Grid Default |
|---|---|---|
| `code_block` | language, code, theme, line_numbers, copy_button | 12×4 |
| `mermaid` | diagram_source | 10×5 |
| `math_equation` | latex_source, display (inline/block) | 8×2 |
| `html_embed` | html, css, js, sandbox | 8×5 |

### 9.4 Interactive Components

| Component Type | Key Props | Grid Default |
|---|---|---|
| `quiz` | questions[], pass_score, show_answers, retry | 10×6 |
| `poll` | question, options[], show_results_after | 6×4 |
| `tabs` | tab_labels[], children_map{} | 12×6 |
| `accordion` | items[], default_open | 10×4 |
| `timeline` | events[] (date, title, description, icon) | 10×6 |
| `button` | label, action_type, url/anchor/event, style | 3×1 |
| `animation` | animation_type, trigger (scroll/click/auto), duration | 6×4 |

### 9.5 Simulation Components

| Component Type | Engine | Grid Default |
|---|---|---|
| `sim_electronics` | Embed: Falstad Circuit Simulator (iframe) | 10×8 |
| `sim_physics` | Embed: PhET Interactive Simulations (iframe) | 10×8 |
| `sim_weather` | Custom Vue + Highcharts simulation | 10×6 |
| `sim_signal` | Custom Vue + DSP.js signal processing | 10×6 |
| `sim_control` | Embed: custom or JSXGraph | 10×6 |
| `sim_embedded` | Wokwi embed (iframe) | 10×8 |

> See Section 20 for the simulation architecture decision and roadmap.

### 9.6 3D & Map Components

| Component Type | Engine | Grid Default |
|---|---|---|
| `model_3d` | Three.js GLTFLoader | 8×6 |
| `map_interactive` | Leaflet.js | 8×6 |

---

## 10. Interactivity Engine

### 10.1 Overview

The no-code Interactivity Engine allows authors to define event-action rules without scripting. Rules are stored per-tutorial in the `interactivity_rules[]` array of the tutorial document.

### 10.2 Rule Schema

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
      "type": "update_component",
      "target_component_id": "block_002",
      "property": "highlighted",
      "value": true
    },
    {
      "type": "show_alert",
      "message": "Temperature exceeded 30°C",
      "severity": "warn"
    },
    {
      "type": "trigger_animation",
      "target_component_id": "block_005",
      "animation": "pulse"
    }
  ]
}
```

### 10.3 Supported Trigger Types

| Trigger Type | Description |
|---|---|
| `mqtt_threshold` | MQTT topic value crosses a threshold |
| `mqtt_equals` | MQTT topic value equals a specific value |
| `page_scroll` | Learner scrolls past a percentage of the page |
| `component_click` | Learner clicks a specific component |
| `quiz_completed` | Learner submits a quiz (with pass/fail variant) |
| `timer` | Fires after N seconds on page load |

### 10.4 Supported Action Types

| Action Type | Description |
|---|---|
| `show_alert` | Toast notification (info/warn/error) |
| `update_component` | Set any `props` value on a target component |
| `trigger_animation` | Run a named animation on a component |
| `scroll_to` | Scroll the page to a target component |
| `show_component` | Make a hidden component visible |
| `hide_component` | Hide a visible component |
| `update_chart` | Push a data point to a Highcharts instance |
| `navigate_url` | Redirect to internal or external URL |

### 10.5 Rule Evaluation

- Rules are evaluated client-side in the viewer (no round-trips)
- Loaded with the page JSON tree on tutorial load
- MQTT-triggered rules evaluated in `mqttStore` when a new message arrives for the subscribed topic
- Non-MQTT rules evaluated in a lightweight `InteractivityEngine` composable

---

## 11. MQTT Architecture

### 11.1 Data Flow

```
External MQTT Broker (ws://host:port)
    │
    │  TCP/WS subscription (aiomqtt in FastAPI)
    ▼
FastAPI MQTT Bridge Service
    │  On message: PUBLISH to Redis channel
    │  Channel key: mqtt:{broker_id}:{topic}
    ▼
Redis Pub/Sub
    │  All FastAPI WebSocket workers subscribed
    ▼
FastAPI WebSocket Hub
    │  Fan-out to all connected frontend clients
    │  subscribed to that topic
    ▼
Frontend mqttStore (Paho MQTT.js via WSS)
    │
    ├── MQTT widget components reactive to store
    └── InteractivityEngine evaluates rules
```

### 11.2 Broker Configuration (Admin)

Stored in MongoDB `mqtt_brokers` collection. Managed by admin in `/admin/mqtt`.

```json
{
  "_id": "ObjectId",
  "name": "Lab Sensors",
  "url": "ws://192.168.1.100:9001",
  "username": "optional",
  "password": "encrypted_at_rest",
  "qos_default": 1,
  "reconnect_delay_ms": 3000,
  "retain_support": true,
  "active": true
}
```

### 11.3 Redis Caching of MQTT Values

- On each MQTT message, the MQTT bridge writes the latest value to Redis:
  `SET mqtt:latest:{broker_id}:{topic} {value} EX 3600`
- When a viewer loads a page with MQTT widgets, the frontend first calls `GET /api/mqtt/latest?broker_id=X&topic=Y` to get the cached last value (avoids blank widget until next message)
- Then opens WebSocket for live updates

### 11.4 Widget No-Code Configuration

All MQTT widget configuration is handled in the builder sidebar. Authors select:
- Broker (dropdown of admin-configured brokers)
- Topic (text input with live test button)
- QoS (0/1/2 dropdown)
- Display type (value/gauge/chart)
- Chart type, window size, thresholds (conditionally shown)

No scripting required at any point.

---

## 12. Database Schemas — MongoDB

### 12.1 `users` Collection

```json
{
  "_id": "ObjectId",
  "username": "string (unique)",
  "email": "string (unique)",
  "hashed_password": "string (bcrypt)",
  "full_name": "string",
  "role": "admin | author | editor | viewer | student",
  "is_active": "boolean",
  "created_at": "ISODate",
  "last_login": "ISODate",
  "preferences": {
    "theme": "light | dark",
    "notifications": "boolean"
  }
}
```

**Indexes:** `{ email: 1 }` unique, `{ username: 1 }` unique, `{ role: 1 }`

---

### 12.2 `tutorials` Collection

```json
{
  "_id": "ObjectId",
  "slug": "string (unique)",
  "title": "string",
  "subtitle": "string",
  "description": "string",
  "category": "string",
  "tags": ["string"],
  "author_id": "ObjectId → users",
  "status": "draft | in_review | approved | published | archived",
  "current_version_id": "ObjectId → versions",
  "published_version_id": "ObjectId → versions",
  "created_at": "ISODate",
  "updated_at": "ISODate",
  "published_at": "ISODate | null",
  "metadata": {
    "seo_title": "string",
    "seo_description": "string",
    "og_image_asset_id": "ObjectId → assets",
    "read_time_minutes": "integer",
    "difficulty": "beginner | intermediate | advanced"
  },
  "workflow": {
    "submitted_at": "ISODate | null",
    "submitted_by": "ObjectId → users | null",
    "reviewed_by": "ObjectId → users | null",
    "reviewed_at": "ISODate | null",
    "approved_by": "ObjectId → users | null",
    "approved_at": "ISODate | null",
    "review_notes": "string | null"
  },
  "interactivity_rules": [
    {
      "id": "string",
      "name": "string",
      "enabled": "boolean",
      "trigger": "object",
      "conditions": ["object"],
      "actions": ["object"]
    }
  ]
}
```

**Indexes:** `{ slug: 1 }` unique, `{ status: 1 }`, `{ author_id: 1 }`, `{ tags: 1 }`, `{ category: 1 }`, text index on `{ title, description }`

---

### 12.3 `versions` Collection

```json
{
  "_id": "ObjectId",
  "tutorial_id": "ObjectId → tutorials",
  "version_number": "integer (auto-increment per tutorial)",
  "created_at": "ISODate",
  "created_by": "ObjectId → users",
  "label": "string (optional, e.g. 'Added circuit diagram')",
  "type": "autosave | manual | published",
  "page_tree": {
    "version": "1.0",
    "layout": ["...component tree array..."]
  },
  "diff_summary": "string (short description of changes from previous version)"
}
```

**Indexes:** `{ tutorial_id: 1, version_number: -1 }`, `{ tutorial_id: 1, type: 1 }`

> **Note:** The full `page_tree` JSON is stored on every version snapshot. For a tutorial with 20KB page trees and 100 versions, this is 2MB — acceptable at target scale. Compression can be added in v2.

---

### 12.4 `assets` Collection

```json
{
  "_id": "ObjectId",
  "filename": "string",
  "original_filename": "string",
  "mime_type": "string",
  "size_bytes": "integer",
  "width": "integer | null",
  "height": "integer | null",
  "storage_path": "string (relative to assets root)",
  "thumbnail_path": "string | null",
  "optimized_path": "string | null",
  "uploaded_by": "ObjectId → users",
  "uploaded_at": "ISODate",
  "tags": ["string"],
  "alt_text": "string",
  "used_in_tutorials": ["ObjectId → tutorials"]
}
```

**Indexes:** `{ uploaded_by: 1 }`, `{ mime_type: 1 }`, `{ uploaded_at: -1 }`

---

### 12.5 `progress` Collection

```json
{
  "_id": "ObjectId",
  "user_id": "ObjectId → users",
  "tutorial_id": "ObjectId → tutorials",
  "read_percentage": "float (0.0–100.0)",
  "last_position": "string (component block_id at last tracked scroll position)",
  "started_at": "ISODate",
  "last_accessed": "ISODate",
  "completed": "boolean",
  "completed_at": "ISODate | null",
  "time_spent_seconds": "integer",
  "quiz_results": [
    {
      "quiz_block_id": "string",
      "score": "integer",
      "max_score": "integer",
      "passed": "boolean",
      "attempt_count": "integer",
      "last_attempt_at": "ISODate"
    }
  ]
}
```

**Indexes:** `{ user_id: 1, tutorial_id: 1 }` unique, `{ tutorial_id: 1 }`, `{ user_id: 1 }`

---

### 12.6 `analytics_events` Collection

```json
{
  "_id": "ObjectId",
  "tutorial_id": "ObjectId → tutorials",
  "user_id": "ObjectId → users | null",
  "session_id": "string",
  "event_type": "view | scroll | quiz_attempt | poll_response | component_click | exit",
  "timestamp": "ISODate",
  "data": {
    "read_percentage": "float | null",
    "component_id": "string | null",
    "quiz_score": "integer | null",
    "time_on_page_seconds": "integer | null"
  }
}
```

**Indexes:** `{ tutorial_id: 1, timestamp: -1 }`, `{ event_type: 1 }`, TTL index `{ timestamp: 1 }` expireAfterSeconds: 63072000 (2 years)

---

### 12.7 `roles_permissions` Collection

```json
{
  "_id": "ObjectId",
  "role": "admin | author | editor | viewer | student",
  "permissions": [
    "tutorial:create",
    "tutorial:read",
    "tutorial:update_own",
    "tutorial:delete_own",
    "tutorial:submit",
    "tutorial:review",
    "tutorial:approve",
    "tutorial:publish",
    "tutorial:read_all",
    "asset:upload",
    "asset:delete_own",
    "user:manage",
    "mqtt:configure",
    "analytics:read"
  ]
}
```

---

### 12.8 `mqtt_brokers` Collection

```json
{
  "_id": "ObjectId",
  "name": "string",
  "url": "string",
  "username": "string | null",
  "password_encrypted": "string | null",
  "qos_default": "integer (0|1|2)",
  "reconnect_delay_ms": "integer",
  "retain_support": "boolean",
  "active": "boolean",
  "created_by": "ObjectId → users",
  "created_at": "ISODate"
}
```

---

## 13. State Management

### 13.1 `builderStore` — Page Tree Management

```typescript
interface BuilderStore {
  pageTree:    PageTree            // current working page tree
  undoStack:   PageTree[]          // max 50 deep clones
  redoStack:   PageTree[]
  selectedId:  string | null       // currently selected block ID
  isDirty:     boolean             // unsaved changes exist
  isSaving:    boolean
  previewMode: 'edit' | 'preview' | 'mobile'
}

actions:
  addComponent(type, gridPos, parentId?)
  removeComponent(id)
  moveComponent(id, newGridPos)
  resizeComponent(id, newSize)
  updateProps(id, propKey, value)
  undo()
  redo()
  saveDraft()          // debounced 3s after last change
  saveManual()         // explicit save button
```

### 13.2 `mqttStore` — Live Data

```typescript
interface MqttStore {
  connections:  Map<string, PahoClient>       // broker_id → client
  topicData:    Map<string, MqttMessage[]>    // topic → last N messages
  status:       Map<string, ConnectionStatus> // broker_id → status
}

actions:
  connect(brokerId, config)
  subscribe(brokerId, topic, qos)
  unsubscribe(brokerId, topic)
  onMessage(brokerId, topic, payload)   // updates topicData, triggers interactivity
  disconnect(brokerId)
```

---

## 14. Storage Architecture

### 14.1 Local File Storage

All media assets stored on the local filesystem:

```
/var/techlearn/assets/
├── images/
│   ├── originals/          ← uploaded file, unchanged
│   ├── optimized/          ← WebP-converted, resized (Pillow)
│   └── thumbnails/         ← 200×200 thumbnails
├── videos/
│   └── originals/          ← stored as-uploaded
├── pdfs/
│   └── originals/
└── other/
    └── originals/
```

### 14.2 Asset Processing Pipeline

```
Upload (multipart POST /api/assets)
  │
  ├── Save original to /originals/
  ├── If image:
  │     Pillow → WebP conversion + resize to max 1920px → /optimized/
  │     Pillow → 200×200 thumbnail → /thumbnails/
  └── MongoDB asset record created
```

### 14.3 Serving Assets

- nginx serves `/var/techlearn/assets/` directly as static files
- FastAPI does **not** serve files — nginx handles all static asset delivery
- Asset URLs: `https://{host}/assets/{relative_path}`

### 14.4 Expected Storage at Scale

| Content Type | Estimate per Tutorial | 10,000 Tutorials |
|---|---|---|
| Images (optimized) | ~2 MB avg | ~20 GB |
| Videos | ~50 MB avg (assumed short clips) | ~500 GB |
| PDFs | ~1 MB avg | ~10 GB |
| DB (MongoDB) | ~50 KB avg page tree + versions | ~2 GB |
| **Total** | | **~530 GB** |

Storage is local disk. RAID or LVM recommended for production. No cloud dependency.

---

## 15. Versioning Strategy

### 15.1 Version Types

| Type | When Created | Trigger |
|---|---|---|
| `autosave` | Every 3 seconds after last change (debounced) | Automatic |
| `manual` | Author clicks "Save Version" | User action |
| `published` | Admin approves and publishes | Workflow action |

### 15.2 Version Lifecycle

```
Draft (working) → autosave snapshots (retained: last 20)
                → manual snapshots (retained: all)
                → published snapshot (retained: all)

Autosave cleanup: keep only the 20 most recent autosave versions per tutorial.
Manual and published versions are never auto-deleted.
```

### 15.3 Version Operations

| Operation | Description |
|---|---|
| **View history** | List all versions with type, timestamp, created_by, diff_summary |
| **Compare** | Side-by-side diff of two versions' page trees (structural JSON diff rendered as human-readable change list) |
| **Restore** | Creates a new `manual` version copied from the selected historical version; does not delete history |
| **Rollback to published** | Restores working draft to the last published version |

### 15.4 Diff Format

Version comparison renders a human-readable change list:

```
Version 12 → Version 13  (Manual save by jsmith, 2025-03-10 14:32 UTC)
──────────────────────────────────────────────────────
+ Added component: mqtt_chart (block_007)
~ Modified component: heading (block_002)
    title: "Weather Station" → "Weather Station Calibration Guide"
~ Modified component: paragraph (block_003)
    text: updated (1247 chars → 1389 chars)
- Removed component: image (block_005)
```

---

## 16. Publishing Workflow

### 16.1 Status State Machine

```
         [Author]         [Editor]       [Admin]
            │                │               │
         CREATE           REVIEW          APPROVE
            │                │               │
          draft ──submit──▶ in_review ──▶ approved ──publish──▶ published
            │                │               │                      │
            │◀──request_changes──────────────│              ──archive──▶ archived
            │
          (edits, repeat)
```

### 16.2 Workflow API Actions

| Action | Endpoint | Permitted Role | Status Transition |
|---|---|---|---|
| Submit for review | POST `/api/tutorials/{id}/submit` | author | draft → in_review |
| Request changes | POST `/api/tutorials/{id}/request_changes` | editor | in_review → draft |
| Approve | POST `/api/tutorials/{id}/approve` | editor | in_review → approved |
| Publish | POST `/api/tutorials/{id}/publish` | admin | approved → published |
| Archive | POST `/api/tutorials/{id}/archive` | admin | published → archived |
| Unpublish | POST `/api/tutorials/{id}/unpublish` | admin | published → draft |

### 16.3 Published Content Separation

- The `published_version_id` field always points to the last published version's `page_tree`
- Authors can edit the working draft without affecting the live published page
- Viewers always receive the `published_version_id` page tree
- This separation is critical: live tutorials are never affected by in-progress edits

---

## 17. API Design

### 17.1 Conventions

- Base path: `/api/v1/`
- Authentication: JWT Bearer token (access token in `Authorization` header; refresh token in `HttpOnly` cookie)
- Response envelope: `{ "data": ..., "meta": { "total"?, "page"?, "per_page"? } }`
- Error envelope: `{ "error": { "code": "string", "message": "string", "details"?: {} } }`
- Pagination: query params `?page=1&per_page=20`
- Filtering: query params `?status=published&category=electronics`

### 17.2 Core Endpoints

#### Auth
```
POST   /api/v1/auth/login
POST   /api/v1/auth/refresh
POST   /api/v1/auth/logout
GET    /api/v1/auth/me
```

#### Tutorials
```
GET    /api/v1/tutorials                    List (filterable, paginated)
POST   /api/v1/tutorials                    Create
GET    /api/v1/tutorials/{id}               Get by ID
GET    /api/v1/tutorials/by-slug/{slug}     Get by slug (viewer)
PUT    /api/v1/tutorials/{id}               Update metadata
DELETE /api/v1/tutorials/{id}               Delete (admin only)
GET    /api/v1/tutorials/{id}/page-tree     Get working page tree
PUT    /api/v1/tutorials/{id}/page-tree     Save page tree (creates autosave version)
POST   /api/v1/tutorials/{id}/submit
POST   /api/v1/tutorials/{id}/approve
POST   /api/v1/tutorials/{id}/publish
POST   /api/v1/tutorials/{id}/archive
POST   /api/v1/tutorials/{id}/unpublish
POST   /api/v1/tutorials/{id}/request-changes
```

#### Versions
```
GET    /api/v1/tutorials/{id}/versions             List versions
GET    /api/v1/tutorials/{id}/versions/{vid}       Get version
POST   /api/v1/tutorials/{id}/versions/{vid}/restore
GET    /api/v1/tutorials/{id}/versions/compare?v1={vid1}&v2={vid2}
```

#### Assets
```
GET    /api/v1/assets                   List (paginated)
POST   /api/v1/assets                   Upload (multipart)
GET    /api/v1/assets/{id}              Get metadata
DELETE /api/v1/assets/{id}              Delete
```

#### Users (admin)
```
GET    /api/v1/users
POST   /api/v1/users
GET    /api/v1/users/{id}
PUT    /api/v1/users/{id}
DELETE /api/v1/users/{id}
```

#### Progress
```
GET    /api/v1/progress/{tutorialId}     Get current user's progress
PUT    /api/v1/progress/{tutorialId}     Update progress
GET    /api/v1/progress                  All progress for current user
```

#### Analytics
```
POST   /api/v1/analytics/events          Batch event ingestion (array)
GET    /api/v1/analytics/{tutorialId}    Aggregated stats (admin/author)
```

#### MQTT
```
GET    /api/v1/mqtt/brokers
POST   /api/v1/mqtt/brokers
PUT    /api/v1/mqtt/brokers/{id}
DELETE /api/v1/mqtt/brokers/{id}
GET    /api/v1/mqtt/latest?broker_id=&topic=     Latest cached value
POST   /api/v1/mqtt/test                          Test connection (admin)
```

#### WebSocket
```
WSS    /ws/mqtt?broker_id=&topic=&token=    Live MQTT data stream
WSS    /ws/notifications?token=             Server-push notifications (workflow)
```

---

## 18. Security

### 18.1 Authentication

- JWT access tokens: 60-minute expiry, stored in memory (Pinia)
- Refresh tokens: 7-day expiry, `HttpOnly` + `SameSite=Strict` cookie
- bcrypt password hashing (cost factor 12)
- Rate limiting on `/api/v1/auth/login`: 5 attempts per minute per IP (Redis counter)

### 18.2 Authorisation

- Every API endpoint validates JWT and checks role permissions via `permissions` decorator
- Resource-level ownership checks: authors can only edit their own tutorials
- Editors and admins can access all tutorials in review/approved state
- Published tutorials readable by all authenticated users (viewers/students)
- Public access (unauthenticated) is a configurable setting per tutorial (default: off)

### 18.3 MQTT Credential Storage

- Broker passwords encrypted at rest using Fernet symmetric encryption
- Encryption key stored in server environment variable — not in database
- Passwords never returned via API (write-only fields in API responses)

### 18.4 Asset Security

- Assets served directly by nginx — no auth check on static files (by design for performance)
- Sensitive files: admins can mark specific assets as `private`, which routes through FastAPI with auth check instead of nginx direct serve
- File type validation on upload: whitelist of allowed MIME types

### 18.5 WebSocket Security

- JWT token required as query parameter on WebSocket connect: `?token={access_token}`
- Token validated on connection; connection dropped if token invalid or expired
- MQTT broker credentials not exposed to frontend — broker connection happens server-side only

### 18.6 Input Validation

- All API inputs validated via Pydantic v2 models
- HTML embeds in the `html_embed` component run inside a sandboxed `<iframe sandbox>` — no parent frame access
- Interactivity rule `actions` validated against whitelist — no arbitrary code execution

---

## 19. Analytics Design

### 19.1 Events Tracked

| Event | Data Captured |
|---|---|
| `view` | tutorial_id, user_id (nullable), session_id, timestamp |
| `scroll` | tutorial_id, user_id, read_percentage (0–100) |
| `exit` | tutorial_id, user_id, read_percentage, time_on_page_seconds |
| `quiz_attempt` | tutorial_id, user_id, quiz_block_id, score, passed |
| `poll_response` | tutorial_id, user_id, poll_block_id, option_selected |
| `component_click` | tutorial_id, user_id, component_id, component_type |

### 19.2 Analytics Aggregation

Events are written to `analytics_events` raw. Aggregated stats computed on-demand (or cached in Redis):

- **Views** — total unique sessions, unique users, per-day trend
- **Completion rate** — % of viewers who reached ≥ 90% read_percentage
- **Drop-off points** — distribution of exit read_percentage values (histogram)
- **Time spent** — mean and median time_on_page_seconds
- **Quiz performance** — pass rate, mean score, attempt distribution

### 19.3 Creator Analytics Dashboard

Author/admin can view per-tutorial stats. Displayed as Highcharts in the dashboard. No third-party analytics service — all data local.

---

## 20. Simulation Architecture

### 20.1 Decision: Embed-First Strategy (v1.0)

For v1.0, all simulations use **external iframe embeds** of established simulation engines. This avoids the significant engineering cost of building custom simulation runtimes while delivering immediate value.

| Simulation Type | Embed Source | Component |
|---|---|---|
| Electronics | Falstad Circuit Simulator (`falstad.com/circuit/circuitjs.html`) | `sim_electronics` |
| Physics | PhET Interactive Simulations (`phet.colorado.edu`) | `sim_physics` |
| Embedded systems | Wokwi (`wokwi.com`) | `sim_embedded` |
| Signal processing | Custom Highcharts + DSP.js | `sim_signal` |
| Weather | Custom Vue + Highcharts | `sim_weather` |
| Control systems | JSXGraph or custom | `sim_control` |

All iframes use `<iframe sandbox="allow-scripts allow-same-origin">`.

### 20.2 v2.0+ Native Simulation Roadmap

Future versions will evaluate replacing iframes with native simulation engines:

| Phase | Target |
|---|---|
| v2.0 | Native electronics simulator (Litegraph.js-based node graph or custom schematic renderer) |
| v2.1 | Native physics (Matter.js 2D physics) |
| v2.2 | Native signal processing (Web Audio API + custom DSP) |
| v3.0 | AI-assisted simulation generation from component config |

---

## 21. Deployment Architecture

### 21.1 Services

All services run on a single Linux host (can be split to multiple hosts later):

```
/opt/techlearn/
├── backend/          ← FastAPI (uvicorn, 1–4 workers)
├── frontend/dist/    ← Vue 3 static build (served by nginx)
├── mosquitto/        ← Mosquitto MQTT broker config
└── scripts/          ← setup, backup, update scripts

External services:
  MongoDB     → localhost:27017  (or MongoDB Atlas for managed option)
  Redis       → localhost:6379
  Mosquitto   → localhost:1883 (TCP) + localhost:9001 (WebSocket)
  nginx       → port 80 (redirect to 443) + port 443 (HTTPS)
```

### 21.2 nginx Configuration Summary

```nginx
server {
    listen 443 ssl http2;

    # Vue SPA
    location / {
        root /opt/techlearn/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # FastAPI
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
    }

    # WebSocket
    location /ws/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
    }

    # MQTT WebSocket (Mosquitto)
    location /mqtt {
        proxy_pass http://127.0.0.1:9001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
    }

    # Assets
    location /assets/ {
        alias /var/techlearn/assets/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

### 21.3 Process Management

All services managed by **systemd**:

- `techlearn-backend.service` — uvicorn FastAPI
- `mongod.service` — MongoDB
- `redis-server.service` — Redis
- `mosquitto.service` — MQTT broker

---

## 22. Scalability Plan

### 22.1 Single Server (v1.0 — up to ~10,000 tutorials, ~500 concurrent users)

- Single uvicorn instance (4 workers)
- MongoDB single node
- Redis single node
- nginx static serving for all assets
- This is the target deployment for v1.0

### 22.2 Scale-Out Path (v2.0+)

| Bottleneck | Solution |
|---|---|
| FastAPI CPU | Add uvicorn workers; later: multiple server instances behind nginx upstream |
| MongoDB read load | Add MongoDB read replica; Redis cache expansion |
| Asset storage | Move to NFS mount or object storage (MinIO) with same nginx proxy |
| MQTT fan-out | Multiple FastAPI WebSocket workers; Redis pub/sub handles fan-out already |
| Concurrent builders | No change required (builder saves are low-frequency DB writes) |

---

## 23. MVP Scope

The following features constitute the MVP and must be completed before any other work:

### MVP Must-Have

- [ ] User authentication (login, JWT, role enforcement)
- [ ] Tutorial CRUD with slug, metadata, category, tags
- [ ] Page builder canvas (GridStack.js + Interact.js)
- [ ] Core components: hero, heading, paragraph, image, video, code_block, quiz
- [ ] MQTT widget (mqtt_chart, mqtt_value) with broker configuration
- [ ] Highcharts chart component (static data)
- [ ] Publishing workflow (draft → in_review → approved → published)
- [ ] Version history (autosave + manual snapshot + restore)
- [ ] Tutorial viewer with progress tracking (read percentage)
- [ ] Asset upload, storage, and retrieval
- [ ] Admin user management

### MVP Explicitly Excluded

- Simulations (electronics, physics, etc.)
- 3D model viewer
- Interactive maps
- Interactivity engine (rules/triggers)
- Analytics dashboard
- AI features
- SEO/OpenGraph metadata
- PDF and Excel export
- Advanced diff/compare UI

---

## 24. Implementation Phases

### Phase 1 — Foundation (Months 1–3)
- Project scaffolding (FastAPI, Vue 3, MongoDB, Redis, nginx, Mosquitto)
- Authentication, user management, role system
- Tutorial CRUD, slug system, metadata
- Asset upload, storage, processing pipeline
- Basic page builder shell (canvas, grid, component palette)

### Phase 2 — Core Builder & Viewer (Months 4–6)
- Full component library (all 9.1 content components + code_block + mermaid + math)
- Property sidebar with dynamic schemas
- Layers panel, undo/redo, autosave
- Versioning system (autosave, manual, restore, compare)
- Publishing workflow state machine
- Tutorial viewer with progress tracking

### Phase 3 — MQTT & Live Data (Months 7–8)
- FastAPI MQTT bridge (aiomqtt + Redis pub/sub)
- WebSocket hub
- MQTT widget components (chart, value, gauge, sensor_feed)
- Admin MQTT broker configuration
- Interactivity engine (rules, triggers, actions)

### Phase 4 — Advanced Components & Analytics (Months 9–11)
- Simulation components (iframe embeds)
- Quiz, poll, timeline, accordion, tabs
- 3D model viewer (Three.js)
- Interactive map (Leaflet.js)
- Analytics event pipeline and creator dashboard
- SEO metadata, OpenGraph

### Phase 5 — Hardening & Scale (Month 12)
- Performance optimisation (query profiling, Redis cache tuning)
- Security audit
- Full acceptance criteria verification
- Documentation and deployment guide
- PyInstaller or Docker packaging for distribution

---

## 25. Future Roadmap — AI Integration

The architecture is designed to accommodate AI content generation in v3.0+. The following hooks must be built in from v1.0:

### 25.1 AI-Ready Architecture Decisions

- Page tree stored as structured JSON (not HTML) — LLM can generate valid component trees directly
- `PropertySchema` per component is machine-readable — AI can generate valid `props` objects
- Component types are an enumerated registry — AI knows the full vocabulary

### 25.2 Planned AI Features (v3.0)

| Feature | Implementation Approach |
|---|---|
| Generate hero section | LLM prompt → `hero` component JSON |
| Generate quiz from page content | LLM reads page tree → generates `quiz` component JSON |
| Generate Mermaid diagram | LLM prompt → `mermaid` component with diagram_source |
| Generate code example | LLM → `code_block` component JSON |
| Suggest chart config | LLM reads MQTT topic context → suggests `mqtt_chart` props |
| Generate full tutorial section | LLM → array of component blocks inserted into page tree |

### 25.3 Required Infrastructure (v3.0)

- LLM integration via FastAPI service (Ollama for self-hosted LLM, or OpenAI API as option)
- Prompt templates stored in MongoDB `ai_prompts` collection
- AI-generated content flagged with `ai_generated: true` in component props for editorial review

---

## 26. Risks & Technical Challenges

| Risk | Impact | Mitigation |
|---|---|---|
| GridStack.js + Interact.js conflict on mobile | High | Mobile authoring not in scope; disable builder on narrow viewports |
| Page tree JSON grows very large for complex tutorials | Medium | Compress large page trees in MongoDB (BSON handles well); add pagination for version list |
| MQTT broker unreachable in viewer | Medium | Show last cached Redis value; graceful "No live data" placeholder |
| Asset storage grows beyond disk capacity | High | Monitor disk via admin dashboard; provide clear storage quota display |
| WebSocket connection scaling (500 concurrent) | Medium | Redis pub/sub fan-out already handles this; test under load in Phase 5 |
| iframe simulation embeds may be blocked by CSP | Medium | Configure CSP to whitelist Falstad, PhET, Wokwi domains; test thoroughly |
| Version history storage growth | Low | Autosave cleanup policy (retain last 20); compress page trees |
| Browser compatibility for QWebEngineView components | Low | Target Chrome/Firefox desktop only for builder; standard web for viewer |
| Interactivity engine complexity | Medium | Limit v1.0 to documented action types; no custom code execution |

---

## 27. Acceptance Criteria

| # | Criterion |
|---|---|
| AC-01 | Author can drag, drop, resize, and reorder components on the builder canvas without writing code |
| AC-02 | All components in Section 9 render correctly in viewer mode |
| AC-03 | MQTT widget displays live data within 2 seconds of a broker message |
| AC-04 | MQTT widget shows last cached value on page load before first live message |
| AC-05 | Page tree is stored as JSON (never HTML) in MongoDB |
| AC-06 | Autosave creates a snapshot 3 seconds after the last change |
| AC-07 | Manual version restore creates a new version without deleting history |
| AC-08 | Publishing workflow enforces Author → Editor → Admin → Publish sequence |
| AC-09 | Authors cannot publish directly; viewers cannot access unpublished content |
| AC-10 | Read percentage progress persists across browser sessions for authenticated users |
| AC-11 | Asset upload processes images to WebP and creates thumbnails |
| AC-12 | Viewer page loads in < 2 seconds on localhost for a 20-component tutorial |
| AC-13 | Mobile viewer reflows all components to single-column layout at < 768px |
| AC-14 | Interactivity rule triggers correct action when MQTT threshold is crossed |
| AC-15 | Version compare shows human-readable diff (added/modified/removed components) |
| AC-16 | Analytics events batch-sent to API; creator can view views and completion rate |
| AC-17 | LRGS broker passwords never returned by any API endpoint |
| AC-18 | All API endpoints enforce role-based permission checks |
| AC-19 | Simulation components render within iframe with sandbox attribute |
| AC-20 | Platform operates fully offline with no external network dependencies at runtime |

---

## 28. Open Questions — Clarification Required

The following questions need answers before finalising certain sections of this specification. They represent genuine design decision points — different answers lead to significantly different implementations.

### Q1 — Multi-tenancy
> Is this platform intended to serve a **single organisation** (one admin, one group of authors and students), or will it need to support **multiple separate tenants** (e.g. multiple schools or agencies, each with their own isolated set of tutorials, users, and data) on one installation?

*Impact: multi-tenancy affects every MongoDB schema, all permission checks, and the entire URL routing structure.*

---

### Q2 — Public vs. authenticated access
> Should published tutorials be **publicly accessible without login** (like a public website), or should learners always be required to **create an account and log in** before reading any content?

*Impact: determines whether progress tracking and analytics can be linked to anonymous users, and whether nginx can serve tutorial pages without FastAPI auth.*

---

### Q3 — Tutorial page structure
> Is each **tutorial a single scrolling page**, or can a tutorial be structured as **multiple sequential pages** (like a course with lessons — e.g. Lesson 1, Lesson 2, Lesson 3)?

*Impact: directly affects the `tutorials` and `versions` schemas, the URL structure, and the progress tracking model.*

---

### Q4 — Collaborative authoring
> Should **multiple authors be able to edit the same tutorial simultaneously** (like Google Docs), or is editing always **exclusive to one person at a time** (with a lock or last-write-wins)?

*Impact: real-time collaborative editing requires a CRDT or OT layer (significant complexity). Exclusive editing is much simpler.*

---

### Q5 — MQTT broker hosting
> Should the platform's **own Mosquitto broker** be the primary broker (with sensors publishing to it directly), or is the platform strictly a **client that connects to external brokers** owned by users? Or both?

*Impact: affects Mosquitto configuration, security model, and whether the platform needs to manage broker user accounts.*

---

### Q6 — Video hosting
> For video components, should the platform support **self-hosted video only** (uploaded and stored locally), or also **external video embeds** (YouTube, Vimeo, etc.)?

*Impact: self-hosted video at scale (~500 GB estimated) is significant storage. External embeds are simpler but break offline operation.*

---

### Q7 — Offline / air-gapped operation
> Does the platform need to work in a **fully air-gapped environment** (no internet access at all), or is it acceptable to load some libraries from CDN (Plotly, MathJax, Leaflet, PhET, Falstad)?

*Impact: fully offline requires bundling all JS libraries and eliminates iframe simulation embeds that point to external domains.*

---

### Q8 — Email / notification system
> Should the publishing workflow send **email notifications** (e.g. "Your tutorial has been submitted for review"), or is **in-app notification only** sufficient?

*Impact: email requires SMTP configuration and an email service; in-app only uses the existing WebSocket notification channel.*

---

### Q9 — Student enrolment / course structure
> Should learners be able to **enrol in courses** (curated sequences of tutorials), or are tutorials always **standalone and independently accessible**?

*Impact: course/enrolment structure requires a `courses` collection, enrolment management, sequential unlock logic, and a significant addition to the progress schema.*

---

### Q10 — Hardware/OS target for deployment
> What is the expected **minimum server hardware** for production deployment? (RAM, CPU, disk) — and should a **Docker Compose** deployment be provided, or is bare-metal/VM systemd deployment sufficient?

*Impact: Docker Compose simplifies deployment and portability significantly but adds complexity to asset storage and PostgreSQL/MongoDB configuration.*

---

*End of Engineering Specification v1.0*
